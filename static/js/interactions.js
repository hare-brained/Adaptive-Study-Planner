document.addEventListener("DOMContentLoaded", function () {
    const navigation = document.querySelector(".site-nav");

    if (navigation) {
        const toggle = navigation.querySelector(".site-nav__toggle");
        const links = navigation.querySelector(".site-nav__links");

        if (toggle && links) {
            toggle.addEventListener("click", function () {
                const isOpen = links.classList.toggle("is-open");
                toggle.setAttribute("aria-expanded", String(isOpen));
                toggle.setAttribute(
                    "aria-label",
                    isOpen ? "Close navigation" : "Open navigation"
                );
            });
        }

        navigation.querySelectorAll(".site-nav__link").forEach(function (link) {
            if (new URL(link.href, window.location.href).pathname === window.location.pathname) {
                link.setAttribute("aria-current", "page");
            }
        });
    }

    document.querySelectorAll("table").forEach(function (table, index) {
        const body = table.tBodies[0];

        if (!body || body.rows.length < 6 || table.dataset.noFilter === "true") {
            return;
        }

        const tools = document.createElement("div");
        const input = document.createElement("input");
        const count = document.createElement("span");
        const inputId = "table-filter-" + index;

        tools.className = "table-tools";
        input.id = inputId;
        input.type = "search";
        input.placeholder = "Search this table...";
        input.setAttribute("aria-label", "Search table rows");
        count.className = "table-tools__count";
        count.setAttribute("aria-live", "polite");
        tools.append(input, count);
        table.parentNode.insertBefore(tools, table);

        function filterRows() {
            const query = input.value.trim().toLocaleLowerCase();
            let visible = 0;

            Array.from(body.rows).forEach(function (row) {
                const matches = row.textContent.toLocaleLowerCase().includes(query);
                row.hidden = !matches;
                if (matches) visible += 1;
            });

            count.textContent = visible + (visible === 1 ? " row" : " rows");
        }

        input.addEventListener("input", filterRows);
        filterRows();
    });

    document.querySelectorAll('input[type="password"]').forEach(function (input) {
        const passwordContainer = input.closest(".password-wrap");
        if (passwordContainer && passwordContainer.querySelector("button")) {
            return;
        }

        const toggle = document.createElement("button");
        toggle.type = "button";
        toggle.className = "password-toggle";
        toggle.textContent = "Show password";
        toggle.setAttribute("aria-pressed", "false");

        toggle.addEventListener("click", function () {
            const visible = input.type === "password";
            input.type = visible ? "text" : "password";
            toggle.textContent = visible ? "Hide password" : "Show password";
            toggle.setAttribute("aria-pressed", String(visible));
        });

        input.insertAdjacentElement("afterend", toggle);
    });

    document.querySelectorAll('form[method="POST"], form[method="post"]').forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (!form.checkValidity()) return;

            const submitter = event.submitter || form.querySelector('button[type="submit"], input[type="submit"]');
            if (!submitter || submitter.disabled) return;

            submitter.dataset.originalLabel = submitter.value || submitter.textContent;
            submitter.disabled = true;
            submitter.classList.add("is-submitting");

            if (submitter.tagName === "INPUT") {
                submitter.value = "Working...";
            } else {
                submitter.textContent = "Working...";
            }
        });
    });
});
