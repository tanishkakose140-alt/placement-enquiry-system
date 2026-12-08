document.addEventListener("DOMContentLoaded", function () {
    // Loading state indicator on forms that opt in via [data-loading-form]
    document.querySelectorAll("form[data-loading-form]").forEach(function (form) {
        form.addEventListener("submit", function () {
            const btn = form.querySelector('button[type="submit"]');
            if (btn && !btn.disabled) {
                const loadingText = btn.getAttribute("data-loading-text") || "Processing...";
                btn.dataset.originalHtml = btn.innerHTML;
                btn.disabled = true;
                btn.innerHTML =
                    '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>' +
                    loadingText;
            }
        });
    });

    // Toggle branches checkbox group when "All Branches" is toggled in Drive Form
    const allBranchesCheckbox = document.getElementById("id_all_branches");
    const branchCheckboxes = document.querySelectorAll('input[name="branches_select"]');
    if (allBranchesCheckbox && branchCheckboxes.length > 0) {
        const syncBranchState = function () {
            const disabled = allBranchesCheckbox.checked;
            branchCheckboxes.forEach(function (cb) {
                cb.disabled = disabled;
                if (disabled) {
                    cb.closest(".form-check")?.classList.add("opacity-50");
                } else {
                    cb.closest(".form-check")?.classList.remove("opacity-50");
                }
            });
        };
        syncBranchState();
        allBranchesCheckbox.addEventListener("change", syncBranchState);
    }

    // Dynamic confirmation modal for Delete / Archive actions
    const confirmModalEl = document.getElementById("confirmActionModal");
    if (confirmModalEl) {
        confirmModalEl.addEventListener("show.bs.modal", function (event) {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            const actionUrl = trigger.getAttribute("data-action-url");
            const title = trigger.getAttribute("data-modal-title") || "Confirm Action";
            const body = trigger.getAttribute("data-modal-body") || "Are you sure you want to proceed?";
            const btnLabel = trigger.getAttribute("data-modal-btn") || "Confirm";
            const btnClass = trigger.getAttribute("data-modal-btn-class") || "btn-danger";

            const modalForm = confirmModalEl.querySelector("#confirmActionForm");
            const modalTitle = confirmModalEl.querySelector(".modal-title");
            const modalBody = confirmModalEl.querySelector(".modal-body-text");
            const submitBtn = confirmModalEl.querySelector("#confirmActionSubmit");

            if (modalForm && actionUrl) modalForm.action = actionUrl;
            if (modalTitle) modalTitle.textContent = title;
            if (modalBody) modalBody.textContent = body;
            if (submitBtn) {
                submitBtn.textContent = btnLabel;
                submitBtn.className = "btn " + btnClass;
            }
        });
    }
});
