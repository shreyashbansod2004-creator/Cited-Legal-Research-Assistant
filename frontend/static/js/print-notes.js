
(function () {
    const printButton = document.getElementById("printResearchNoteButton");

    if (!printButton) return;

    printButton.addEventListener("click", async function () {
        if (!window.currentThreadId) {
            alert("Please select a research thread first.");
            return;
        }

        const printWindow = window.open("", "_blank");

        if (!printWindow) {
            alert("Please allow pop-ups to print your research note.");
            return;
        }

        try {
            const response = await fetch(
                `/threads/${window.currentThreadId}`
            );

            if (!response.ok) {
                throw new Error("Could not load the research thread.");
            }

            const data = await response.json();

            const escapeHTML = (value) =>
                String(value ?? "").replace(/[&<>"']/g, (char) => ({
                    "&": "&amp;",
                    "<": "&lt;",
                    ">": "&gt;",
                    '"': "&quot;",
                    "'": "&#39;"
                })[char]);

            const messages = (data.messages || []).map((message, index) => {
                const sources = (message.used_sources || []).map(source => `
                    <li>
                        <strong>${escapeHTML(
                            source.document_title || source.document || "Legal document"
                        )}</strong>
                        — ${escapeHTML(source.provision_type || "Provision")}
                        ${escapeHTML(source.provision_number || "")}
                        ${source.page ? ` — Page ${escapeHTML(source.page)}` : ""}
                    </li>
                `).join("");

                const verified = message.citation_verification?.verified;

                return `
                    <article class="message">
                        <h2>Research ${index + 1}</h2>
                        <h3>Question</h3>
                        <p>${escapeHTML(message.question)}</p>
                        <h3>Answer</h3>
                        <p class="answer">${escapeHTML(message.answer)}</p>
                        <p class="status">
                            ${verified
                                ? "Citations verified"
                                : "Verification incomplete or insufficient sources"}
                        </p>
                        <h3>Legal Sources</h3>
                        <ul>${sources || "<li>No sources recorded.</li>"}</ul>
                        <small>${escapeHTML(message.created_at || "")}</small>
                    </article>
                `;
            }).join("");

            const pinned = (data.pinned_provisions || []).map(item => `
                <li>
                    <strong>${escapeHTML(item.document_title)}</strong>
                    — Section/Rule ${escapeHTML(item.provision_number)}
                    <p>${escapeHTML(item.provision_title || "")}</p>
                </li>
            `).join("");

            printWindow.document.write(`
                <!DOCTYPE html>
                <html lang="en">
                <head>
                    <meta charset="UTF-8">
                    <title>Legal Research Note</title>
                    <style>
                        body {
                            font-family: Arial, sans-serif;
                            max-width: 850px;
                            margin: 35px auto;
                            padding: 20px;
                            color: #1f2937;
                            line-height: 1.6;
                        }
                        h1 { color: #173b70; }
                        h2 { color: #2563eb; }
                        .message {
                            border-bottom: 1px solid #ddd;
                            padding: 20px 0;
                            page-break-inside: avoid;
                        }
                        .answer { white-space: pre-wrap; }
                        .status { color: #2563eb; font-weight: bold; }
                        @media print {
                            body { margin: 0; }
                        }
                    </style>
                </head>
                <body>
                    <h1>Cited Legal Research Assistant</h1>
                    <p>Research Note — ${escapeHTML(new Date().toLocaleString())}</p>
                    <h2>${escapeHTML(data.thread?.title || "Research Thread")}</h2>
                    ${messages}
                    <h2>Pinned Legal Provisions</h2>
                    <ul>${pinned || "<li>No pinned provisions.</li>"}</ul>
                </body>
                </html>
            `);

            printWindow.document.close();
            printWindow.onload = () => {
                printWindow.focus();
                printWindow.print();
            };

        } catch (error) {
            printWindow.close();
            alert(error.message);
        }
    });
})();
