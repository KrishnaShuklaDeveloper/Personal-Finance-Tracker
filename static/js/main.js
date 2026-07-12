// Sidebar toggle (mobile + desktop collapse)
document.addEventListener('DOMContentLoaded', function () {
    const toggleBtn = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', function () {
            if (window.innerWidth <= 991) {
                sidebar.classList.toggle('show');
            } else {
                sidebar.classList.toggle('collapsed');
            }
        });
    }

    // Auto-dismiss alerts after 5 seconds
    document.querySelectorAll('.alert').forEach(function (alertEl) {
        setTimeout(function () {
            const alert = bootstrap.Alert.getOrCreateInstance(alertEl);
            if (alert) alert.close();
        }, 5000);
    });

    // Confirm-before-delete safety net for any element with data-confirm
    document.querySelectorAll('[data-confirm]').forEach(function (el) {
        el.addEventListener('submit', function (e) {
            if (!confirm(el.getAttribute('data-confirm'))) {
                e.preventDefault();
            }
        });
    });

    // Sync category dropdown options when the transaction type changes
    const typeSelect = document.getElementById('id_type');
    if (typeSelect) {
        typeSelect.addEventListener('change', function () {
            const categorySelect = document.getElementById('id_category');
            if (!categorySelect) return;
            Array.from(categorySelect.options).forEach(function (opt) {
                opt.hidden = false;
            });
        });
    }
});
