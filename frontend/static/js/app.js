
"use strict";

// --------------------------------------------------
// 1. DOM helpers and application state
// --------------------------------------------------

const $ = (id) => document.getElementById(id);

let allDocuments = [];
let selectedProvisionText = "";
let currentThreadId = null;

Object.defineProperty(window, "currentThreadId", {
    get: () => currentThreadId
});
let notificationTimeout = null;


// --------------------------------------------------
// 2. API helper
// --------------------------------------------------

async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        },
        ...options
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            data.detail || `Request failed (${response.status})`
        );
    }

    return data;
}


// --------------------------------------------------
// 3. Navigation between application views
// --------------------------------------------------

function showView(viewName) {
    const researchView = $("researchView");
    const libraryView = $("libraryView");

    researchView.classList.toggle(
        "hidden",
        viewName !== "research"
    );

    researchView.classList.toggle(
        "active",
        viewName === "research"
    );

    libraryView.classList.toggle(
        "hidden",
        viewName !== "library"
    );

    libraryView.classList.toggle(
        "active",
        viewName === "library"
    );

    document.querySelectorAll("[data-view]").forEach((button) => {
        button.classList.toggle(
            "active",
            button.dataset.view === viewName &&
            button.classList.contains("nav-item")
        );
    });

    $("currentPageName").textContent =
        viewName === "library" ? "Legal Library" : "Research";

    if (viewName === "library" && allDocuments.length === 0) {
        loadDocuments();
    }
}

document.querySelectorAll("[data-view]").forEach((button) => {
    button.addEventListener("click", () => {
        showView(button.dataset.view);
    });
});


// --------------------------------------------------
// 4. Load all legal documents
// --------------------------------------------------

async function loadDocuments() {
    const tree = $("documentTree");

    tree.innerHTML = `
        <div class="loading-state">
            Loading legal documents...
        </div>
    `;

    try {
        const data = await apiRequest("/library/documents");

        allDocuments = data.documents || [];

        const totalProvisions = allDocuments.reduce(
            (total, document) => total + document.provision_count,
            0
        );

        $("sidebarDocumentCount").textContent =
            `${data.total_documents} documents`;

        $("libraryDocumentCount").textContent =
            data.total_documents;

        $("libraryProvisionCount").textContent =
            totalProvisions;

        $("documentPanelCount").textContent =
            data.total_documents;

        renderDocuments(allDocuments);

    } catch (error) {
        tree.innerHTML = `
            <div class="error-state">
                Could not load legal documents.<br>
                ${escapeHTML(error.message)}
            </div>
        `;

        showNotification(error.message, true);
    }
}


// --------------------------------------------------
// 5. Render the document tree
// --------------------------------------------------

function renderDocuments(documents) {
    const tree = $("documentTree");

    if (documents.length === 0) {
        tree.innerHTML = `
            <div class="empty-state">
                No matching legal documents found.
            </div>
        `;
        return;
    }

    tree.innerHTML = documents.map((document) => `
        <div class="document-node" data-document-id="${document.id}">

            <button
                class="document-button"
                data-document-id="${document.id}"
                aria-expanded="false"
            >
                <span class="expand-icon">›</span>

                <span class="document-name">
                    ${escapeHTML(document.title)}
                </span>

                <span class="document-count">
                    ${document.provision_count}
                </span>
            </button>

            <div class="provision-list hidden"
                 id="provisions-${document.id}">
            </div>

        </div>
    `).join("");

    tree.querySelectorAll(".document-button").forEach((button) => {
        button.addEventListener("click", () => {
            toggleDocument(
                Number(button.dataset.documentId),
                button
            );
        });
    });
}


// --------------------------------------------------
// 6. Expand or collapse a document
// --------------------------------------------------

async function toggleDocument(documentId, button) {
    const provisionList = $(`provisions-${documentId}`);

    const isExpanded =
        button.getAttribute("aria-expanded") === "true";

    if (isExpanded) {
        button.setAttribute("aria-expanded", "false");
        provisionList.classList.add("hidden");

        button.querySelector(".expand-icon").textContent = "›";

        return;
    }

    button.setAttribute("aria-expanded", "true");
    button.querySelector(".expand-icon").textContent = "⌄";

    provisionList.classList.remove("hidden");

    if (provisionList.dataset.loaded === "true") {
        return;
    }

    provisionList.innerHTML = `
        <div class="loading-state small">
            Loading provisions...
        </div>
    `;

    try {
        const data = await apiRequest(
            `/library/documents/${documentId}/provisions`
        );

        renderProvisions(documentId, data.provisions);

        provisionList.dataset.loaded = "true";

    } catch (error) {
        provisionList.innerHTML = `
            <div class="error-state">
                ${escapeHTML(error.message)}
            </div>
        `;
    }
}


// --------------------------------------------------
// 7. Render provisions under a document
// --------------------------------------------------

function renderProvisions(documentId, provisions) {
    const container = $(`provisions-${documentId}`);

    if (!provisions.length) {
        container.innerHTML = `
            <div class="empty-state">
                No provisions available.
            </div>
        `;
        return;
    }

    container.innerHTML = provisions.map((provision) => `
        <button
            class="provision-button"
            data-provision-id="${provision.id}"
        >
            <span class="provision-number">
                ${escapeHTML(String(provision.provision_number))}
            </span>

            <span class="provision-title">
                ${escapeHTML(provision.provision_title || "Untitled provision")}
            </span>
        </button>
    `).join("");

    container.querySelectorAll(".provision-button").forEach((button) => {
        button.addEventListener("click", () => {
            container.querySelectorAll(".provision-button")
                .forEach((item) => item.classList.remove("selected"));

            button.classList.add("selected");

            loadProvision(
                Number(button.dataset.provisionId)
            );
        });
    });
}


// --------------------------------------------------
// 8. Load exact legal text of a provision
// --------------------------------------------------

async function loadProvision(provisionId) {
    $("emptyViewer").classList.add("hidden");
    $("provisionViewer").classList.remove("hidden");

    $("viewerTitle").textContent = "Loading provision...";
    $("viewerDocument").textContent = "";
    $("viewerLegalText").textContent = "Retrieving legal text...";

    try {
        const data = await apiRequest(
            `/library/provisions/${provisionId}`
        );

        $("viewerTitle").textContent =
            data.provision_title || "Untitled provision";

        $("viewerDocument").textContent =
            data.document_title;

        $("viewerNumber").textContent =
            data.provision_number;

        $("viewerSourceType").textContent =
            data.source_type;

        const startPage = data.start_page;
        const endPage = data.end_page;

        if (startPage == null) {
            $("viewerPages").textContent = "Not available";
        } else if (endPage != null && endPage !== startPage) {
            $("viewerPages").textContent =
                `${startPage}–${endPage}`;
        } else {
            $("viewerPages").textContent = startPage;
        }

        selectedProvisionText = data.legal_text || "";

        $("viewerLegalText").textContent =
            selectedProvisionText || "No legal text available.";

    } catch (error) {
        $("viewerTitle").textContent = "Unable to load provision";
        $("viewerLegalText").textContent = error.message;

        showNotification(error.message, true);
    }
}


// --------------------------------------------------
// 9. Search documents in the library
// --------------------------------------------------

$("librarySearch").addEventListener("input", (event) => {
    const query = event.target.value.trim().toLowerCase();

    const filteredDocuments = allDocuments.filter((document) =>
        document.title.toLowerCase().includes(query)
    );

    renderDocuments(filteredDocuments);

    if (!query) {
        return;
    }

    if (filteredDocuments.length === 0) {
        $("documentTree").innerHTML = `
            <div class="empty-state">
                No document title matches.<br>
                Try the Research page for full-text searching.
            </div>
        `;
    }
});


// --------------------------------------------------
// 10. Research thread: create a new thread
// --------------------------------------------------

async function createResearchThread(title) {
    const data = await apiRequest("/threads", {
        method: "POST",
        body: JSON.stringify({
            title: title || "New research thread"
        })
    });

    currentThreadId = data.id;

    await loadResearchThreads();

    return data;
}


// --------------------------------------------------
// 11. Research thread: load sidebar history
// --------------------------------------------------

async function loadResearchThreads() {
    const container = $("threadList");

    if (!container) {
        return;
    }

    container.innerHTML = `
        <div class="loading-state small">
            Loading research history...
        </div>
    `;

    try {
        const data = await apiRequest("/threads");
        const threads = data.threads || [];

        if (threads.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    No research threads yet.
                </div>
            `;
            return;
        }

        container.innerHTML = threads.map((thread) => `
            <button
                type="button"
                class="thread-item ${Number(thread.id) === currentThreadId ? "active" : ""}"
                data-thread-id="${thread.id}"
                title="${escapeHTML(thread.title)}"
            >
                <span class="thread-item-title">
                    ${escapeHTML(thread.title)}
                </span>

                <span class="thread-item-count">
                    ${thread.message_count} messages
                </span>
            </button>
        `).join("");

        container.querySelectorAll(".thread-item").forEach((button) => {
            button.addEventListener("click", () => {
                loadResearchThread(
                    Number(button.dataset.threadId)
                );
            });
        });

    } catch (error) {
        container.innerHTML = `
            <div class="error-state">
                Could not load research history.
            </div>
        `;

        showNotification(error.message, true);
    }
}


// --------------------------------------------------
// 12. Research thread: open an existing thread
// --------------------------------------------------

async function loadResearchThread(threadId) {
    try {
        const data = await apiRequest(`/threads/${threadId}`);

        currentThreadId = threadId;

        $("answerSection").classList.remove("hidden");

        $("answerStatus").textContent =
            `${data.messages.length} saved messages`;

        $("answerText").textContent =
            data.thread.title;

        $("answerSources").innerHTML = "";

        renderThreadConversation(data.messages || []);
        renderPinnedProvisions(data.pinned_provisions || []);

        await loadResearchThreads();

    } catch (error) {
        showNotification(error.message, true);
    }
}


// --------------------------------------------------
// 13. Render complete saved conversation
// --------------------------------------------------

function renderThreadConversation(messages) {
    const answerSection = $("answerSection");

    let conversation = $("threadConversation");

    if (!conversation) {
        conversation = document.createElement("div");
        conversation.id = "threadConversation";
        conversation.className = "thread-conversation";

        answerSection.appendChild(conversation);
    }

    conversation.innerHTML = "";

    if (!messages.length) {
        const empty = document.createElement("p");
        empty.className = "empty-state";
        empty.textContent = "This thread has no saved messages yet.";
        conversation.appendChild(empty);
        return;
    }

    messages.forEach((message) => {
        const card = document.createElement("article");
        card.className = "thread-message";

        const questionHeading = document.createElement("h3");
        questionHeading.textContent = "Question";

        const questionText = document.createElement("p");
        questionText.textContent = message.question;

        const answerHeading = document.createElement("h3");
        answerHeading.textContent = "Answer";

        const answerText = document.createElement("p");
        answerText.textContent = message.answer;

        card.appendChild(questionHeading);
        card.appendChild(questionText);
        card.appendChild(answerHeading);
        card.appendChild(answerText);

        const verification = message.citation_verification || {};

        const status = document.createElement("p");
        status.className = "thread-citation-status";
        status.textContent = verification.verified
            ? "Citations verified"
            : "Verification incomplete or insufficient sources";

        card.appendChild(status);

        const sources = message.used_sources || [];

        if (sources.length > 0) {
            const sourcesHeading = document.createElement("h4");
            sourcesHeading.textContent = "Sources";
            card.appendChild(sourcesHeading);

            sources.forEach((source) => {
                const sourceItem = document.createElement("p");
                sourceItem.className = "thread-source";

                const documentName =
                    source.document_title ||
                    source.document ||
                    "Legal document";

                const provisionName = source.provision_type
                    ? `${source.provision_type} ${source.provision_number || ""}`
                    : source.provision_number || "";

                sourceItem.textContent =
                    `${documentName} — ${provisionName}`;

                card.appendChild(sourceItem);

                const pinButton = document.createElement("button");
                pinButton.type = "button";
                pinButton.className = "pin-provision-button";
                pinButton.textContent = "Pin provision";
                pinButton.addEventListener("click", () => pinLegalSource(source));
                card.appendChild(pinButton);
            });
        }

        const date = document.createElement("small");
        date.textContent = message.created_at || "";
        card.appendChild(date);

        conversation.appendChild(card);
    });
}


// --------------------------------------------------
// Display pinned legal provisions for the active thread
// --------------------------------------------------

function renderPinnedProvisions(provisions) {
    const section = $("pinnedProvisionsSection");
    const container = $("pinnedProvisions");

    if (!section || !container) return;

    container.innerHTML = "";

    if (!provisions || provisions.length === 0) {
        section.hidden = true;
        return;
    }

    section.hidden = false;

    provisions.forEach((provision) => {
        const card = document.createElement("div");
        card.className = "pinned-provision-card";

        const title = document.createElement("p");
        title.className = "pinned-provision-title";
        title.textContent = `${provision.document_title} — Section/Rule ${provision.provision_number}`;

        const details = document.createElement("p");
        details.className = "pinned-provision-details";
        details.textContent = provision.provision_title || "Legal provision";

        const unpinButton = document.createElement("button");
        unpinButton.type = "button";
        unpinButton.className = "unpin-provision-button";
        unpinButton.textContent = "Unpin";
        unpinButton.addEventListener("click", () => unpinProvision(provision.provision_id));

        card.appendChild(title);
        card.appendChild(details);
        card.appendChild(unpinButton);
        container.appendChild(card);
    });
}


async function unpinProvision(provisionId) {
    if (!currentThreadId) return;

    try {
        await apiRequest(`/threads/${currentThreadId}/pins/${provisionId}`, {
            method: "DELETE"
        });

        showNotification("Legal provision unpinned.");
        await loadResearchThread(currentThreadId);
    } catch (error) {
        showNotification(error.message, true);
    }
}


// --------------------------------------------------
// 14. Start a new research thread
// --------------------------------------------------

const newThreadButton = $("newThreadButton");

if (newThreadButton) {
    newThreadButton.addEventListener("click", async () => {
        try {
            await createResearchThread("New research thread");

            $("question").value = "";

            $("answerSection").classList.add("hidden");

            const conversation = $("threadConversation");

            if (conversation) {
                conversation.innerHTML = "";
            }

            $("question").focus();

            showNotification("New research thread created.");

        } catch (error) {
            showNotification(error.message, true);
        }
    });
}


// --------------------------------------------------
// 15. Submit an AI legal research question
// --------------------------------------------------

$("researchForm").addEventListener("submit", async (event) => {
    event.preventDefault();

    const question = $("question").value.trim();

    if (!question) {
        showNotification("Please enter a legal question.", true);
        return;
    }

    const button = $("askButton");

    button.disabled = true;

    button.innerHTML = `
        <span>Researching...</span>
        <span>◌</span>
    `;

    $("answerSection").classList.remove("hidden");
    $("answerStatus").textContent = "Working";

    $("answerText").textContent =
        "Searching the legal corpus and preparing an answer...";

    $("answerSources").innerHTML = "";

    const conversation = $("threadConversation");

    if (conversation) {
        conversation.innerHTML = "";
    }

    try {
        // First, generate the legal research answer.
        const data = await apiRequest("/ask", {
            method: "POST",
            body: JSON.stringify({
                query: question,
                limit: 5
            })
        });

        $("answerText").textContent =
            data.answer || "No answer was returned.";

        const verification =
            data.citation_verification || {};

        $("answerStatus").textContent =
            verification.verified
                ? "Citations verified"
                : "Verification incomplete or insufficient sources";

        renderAnswerSources(data.used_sources || []);

        // Create a thread automatically if none is selected.
        if (!currentThreadId) {
            const title = question.length > 65
                ? question.substring(0, 62) + "..."
                : question;

            await createResearchThread(title);
        }

        // Save the question, answer and citation information.
        await apiRequest(
            `/threads/${currentThreadId}/messages`,
            {
                method: "POST",
                body: JSON.stringify({
                    question: question,
                    answer: data.answer || "No answer was returned.",
                    used_sources: data.used_sources || [],
                    citation_verification: verification
                })
            }
        );

        // Refresh the sidebar and show the saved conversation.
        await loadResearchThreads();
        await loadResearchThread(currentThreadId);

        showNotification("Research answer saved to this thread.");

    } catch (error) {
        $("answerStatus").textContent = "Request or save failed";

        showNotification(error.message, true);

        // Keep any answer already generated visible.
        if (!$("answerText").textContent) {
            $("answerText").textContent = error.message;
        }

    } finally {
        button.disabled = false;

        button.innerHTML = `
            <span>Ask legal question</span>
            <span>→</span>
        `;
    }
});


async function pinLegalSource(source) {
    if (!currentThreadId) {
        showNotification("Create or select a research thread first.", true);
        return;
    }

    try {
        const documentName = source.document_title || source.document;
        const provisionNumber = String(source.provision_number || "");

        if (!documentName || !provisionNumber) {
            throw new Error("The source is missing its document or provision reference.");
        }

        if (!allDocuments.length) {
            const documentsData = await apiRequest("/library/documents");
            allDocuments = documentsData.documents || [];
        }

        const document = allDocuments.find((item) => item.title === documentName);

        if (!document) {
            throw new Error("Could not find this document in the legal library.");
        }

        const provisionsData = await apiRequest(`/library/documents/${document.id}/provisions`);
        const provision = (provisionsData.provisions || []).find(
            (item) => String(item.provision_number) === provisionNumber
        );

        if (!provision) {
            throw new Error(`Could not find provision ${provisionNumber} in the legal library.`);
        }

        await apiRequest(`/threads/${currentThreadId}/pins`, {
            method: "POST",
            body: JSON.stringify({ provision_id: provision.id })
        });

        showNotification("Legal provision pinned to this thread.");
        await loadResearchThread(currentThreadId);
    } catch (error) {
        showNotification(error.message, true);
    }
}


// --------------------------------------------------
// 16. Render answer sources
// --------------------------------------------------

function renderAnswerSources(sources) {
    const container = $("answerSources");

    if (!sources.length) {
        container.innerHTML = `
            <p class="empty-state">
                No supporting sources were returned.
            </p>
        `;
        return;
    }

    container.innerHTML = sources.map((source) => `
        <div class="answer-source">
            <strong>
                ${escapeHTML(source.document_title || source.document || "Legal document")}
            </strong>

            <span>
                ${escapeHTML(
                    source.provision_type
                        ? `${source.provision_type} ${source.provision_number || ""}`
                        : source.provision_number || ""
                )}
            </span>

            <button
                type="button"
                class="pin-provision-button"
                data-source-index="${sources.indexOf(source)}"
            >Pin provision</button>
        </div>
    `).join("");

    container.querySelectorAll(".pin-provision-button").forEach((button) => {
        button.addEventListener("click", () => {
            const source = sources[Number(button.dataset.sourceIndex)];
            pinLegalSource(source);
        });
    });
}


// --------------------------------------------------
// 17. Copy selected legal provision
// --------------------------------------------------

$("copyProvisionButton").addEventListener("click", async () => {
    if (!selectedProvisionText) {
        showNotification("No legal text is selected.", true);
        return;
    }

    try {
        await navigator.clipboard.writeText(selectedProvisionText);
        showNotification("Legal text copied.");
    } catch (error) {
        showNotification(
            "Could not copy text. Select and copy it manually.",
            true
        );
    }
});


// --------------------------------------------------
// 18. Notification helper
// --------------------------------------------------

function showNotification(message, isError = false) {
    const notification = $("notification");

    notification.textContent = message;
    notification.classList.remove("hidden", "error");

    if (isError) {
        notification.classList.add("error");
    }

    clearTimeout(notificationTimeout);

    notificationTimeout = setTimeout(() => {
        notification.classList.add("hidden");
    }, 4000);
}


// --------------------------------------------------
// 19. Escape HTML to prevent unsafe markup injection
// --------------------------------------------------

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, (character) => {
        const replacements = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        };

        return replacements[character];
    });
}


// --------------------------------------------------
// 20. Initialize application
// --------------------------------------------------

async function initializeApplication() {
    try {
        await loadDocuments();
        await loadResearchThreads();
    } catch (error) {
        showNotification(error.message, true);
    }
}

initializeApplication();
