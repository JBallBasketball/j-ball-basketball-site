// Admin page: "Update Events" / "Update Sponsors" buttons, plus a login expiry check

const auth = encodeURIComponent(new URLSearchParams(window.location.search).get('auth'));

for (const button of document.querySelectorAll('[data-admin-action]')) {
    button.addEventListener('click', async () => {
        const spinner = button.previousElementSibling;
        button.hidden = true;
        spinner.hidden = false;

        const response = await fetch(`/api/${button.dataset.adminAction}/?auth=${auth}`, {method: 'POST'})
            .catch(() => null);
        if (response?.status !== 200) {
            alert(`${button.textContent} failed!`);
        }

        spinner.hidden = true;
        button.hidden = false;
    });
}

// Send the user back to the login page once their login expires (after 1 hour)
setInterval(async () => {
    const response = await fetch(`/api/check-login-validity/?auth=${auth}`);
    if (response.status !== 200) {
        window.location.replace('/admin-login/');
    }
}, 10000);
