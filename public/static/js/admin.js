// Admin page dashboard: the "Update Events" / "Update Sponsors" buttons. The content editor is admin-editor.js.
// The login lives in an HttpOnly session cookie that the browser sends along automatically.

for (const button of document.querySelectorAll('[data-admin-action]')) {
    button.addEventListener('click', async () => {
        const spinner = button.previousElementSibling;
        button.hidden = true;
        spinner.hidden = false;

        const response = await fetch(`/api/admin/${button.dataset.adminAction}/`, {method: 'POST'})
            .catch(() => null);
        if (response?.status === 401) {
            // The login expired (after 8 hours) or the account was removed from ADMIN_EMAILS
            window.location.replace('/admin-login/');
            return;
        }
        if (response?.status !== 200) {
            alert(`${button.textContent} failed!`);
        }

        spinner.hidden = true;
        button.hidden = false;
    });
}
