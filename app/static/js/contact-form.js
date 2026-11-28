// Sends any form with the "contact-form" class (contact and merch forms) in the background and shows the
// result below the Send button. A form can set data-success-message to change the thank-you text.

const CONTACT_ERROR_MESSAGE = "Sorry, your message couldn't be sent. Please email us directly.";

function showContactStatus(statusElement, type, message) {
    statusElement.className = `contact-form-status mt-3 alert alert-${type}`;
    statusElement.textContent = message;
    statusElement.hidden = false;
}

for (const form of document.querySelectorAll('.contact-form')) {
    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const button = form.querySelector('button[type=submit]');
        const status = form.querySelector('.contact-form-status');
        button.disabled = true;

        try {
            const response = await fetch(form.action, {method: 'POST', body: new FormData(form)});
            const result = await response.json().catch(() => ({}));
            if (!result.success) {
                throw new Error(result.error || CONTACT_ERROR_MESSAGE);
            }
            showContactStatus(status, 'success', form.dataset.successMessage || "Thanks! Your message has been sent.");
            form.reset();
        } catch (error) {
            showContactStatus(status, 'danger', error.message || CONTACT_ERROR_MESSAGE);
        } finally {
            button.disabled = false;
            // Each Turnstile token only works once, so get a fresh one for the next message
            window.turnstile?.reset();
        }
    });
}
