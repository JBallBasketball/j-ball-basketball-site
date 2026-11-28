// Admin page content editor: the section tabs (Home, Signup, ...) and History.
// The forms are built by templates/partials/admin_fields.html from app/content_schema.py. Each control has
// data-field (its key) and data-type; lists hold [data-item] cards. Saving sends a section's values as JSON,
// and the server validates them and answers with any errors by field path, like "tournaments.1.title".

const MAX_IMAGE_SIDE = 2400;
const dirtyForms = new Set();
let pendingUploads = 0;
let nextControlId = 0;

// ---------- Talking to the server ----------

async function readResult(response) {
    if (!response) {
        return {success: false, error: "Couldn't reach the server. Check your connection and try again."};
    }
    if (response.status === 401) {
        // Don't redirect: that would throw away unsaved edits
        return {success: false, error: 'Your login expired. Log in again in a new tab (keep this one open), then try again.'};
    }
    if (response.status === 413) {
        return {success: false, error: 'That file is too big.'};
    }
    const result = await response.json().catch(() => null);
    return result ?? {success: false, error: `Something went wrong (error ${response.status}). Please try again.`};
}

async function post(url, body) {
    const options = {method: 'POST'};
    if (body instanceof FormData) {
        options.body = body;
    } else {
        options.headers = {'Content-Type': 'application/json'};
        options.body = JSON.stringify(body ?? {});
    }
    return readResult(await fetch(url, options).catch(() => null));
}

function showStatus(form, type, message) {
    const status = form.querySelector('.admin-form-status');
    status.className = `admin-form-status ms-2 text-${type}`;
    status.textContent = message;
}

// ---------- Labels ----------

// Cards added with "Add" are copies, so ids are handed out here instead of in the template
function labelControls(root) {
    for (const field of root.querySelectorAll('.admin-field')) {
        const control = field.querySelector(
            ':scope > input, :scope > textarea, :scope > .form-check > input, :scope > div > div > [data-image-input]');
        const label = field.querySelector(':scope > label, :scope > .form-check > label');
        if (control && label) {
            control.id = `admin-control-${nextControlId++}`;
            label.htmlFor = control.id;
        }
    }
}

// ---------- Reading a form ----------

// Returns the values of the fields directly in scope (a section form or one list card), and fills paths
// with each field's path -> its .admin-field element, for showing errors
function collect(scope, prefix, paths) {
    const data = {};
    for (const control of scope.querySelectorAll('[data-field]')) {
        // Skip fields that belong to a card inside this scope; they're collected with their card
        if (control.parentElement.closest('[data-item], [data-section]') !== scope) {
            continue;
        }
        const key = control.dataset.field;
        const path = prefix + key;
        paths.set(path, control.closest('.admin-field'));

        switch (control.dataset.type) {
            case 'list':
                data[key] = [...control.querySelectorAll(':scope > [data-item]')]
                    .map((item, index) => collect(item, `${path}.${index}.`, paths));
                break;
            case 'checkbox':
                data[key] = control.checked;
                break;
            case 'tags':
                data[key] = control.value.split(',').map((tag) => tag.trim()).filter(Boolean);
                break;
            default:
                data[key] = control.value;
        }
    }
    return data;
}

function clearErrors(form) {
    for (const error of form.querySelectorAll('[data-error]')) {
        error.hidden = true;
    }
    for (const control of form.querySelectorAll('.is-invalid')) {
        control.classList.remove('is-invalid');
    }
}

function showErrors(paths, errors) {
    let first = null;
    for (const [path, message] of Object.entries(errors)) {
        const field = paths.get(path);
        if (!field) {
            continue;
        }
        const error = field.querySelector(':scope > [data-error]');
        error.textContent = message;
        error.hidden = false;
        field.querySelector(':scope > input, :scope > textarea, :scope > div > div > [data-image-input]')
            ?.classList.add('is-invalid');
        first ??= field;
    }
    first?.scrollIntoView({behavior: 'smooth', block: 'center'});
}

// ---------- Unsaved changes ----------

function setDirty(form, dirty) {
    if (dirty) {
        dirtyForms.add(form);
    } else {
        dirtyForms.delete(form);
    }
    const tab = document.querySelector(`[data-bs-target="#${form.closest('.tab-pane').id}"]`);
    tab.querySelector('.admin-unsaved-dot').hidden = !dirty;
}

window.addEventListener('beforeunload', (event) => {
    if (dirtyForms.size || pendingUploads) {
        event.preventDefault();
    }
});

// ---------- Saving ----------

async function saveSection(form) {
    if (pendingUploads) {
        showStatus(form, 'danger', 'Wait for the photo upload to finish, then save.');
        return;
    }
    const button = form.querySelector('button[type=submit]');
    const paths = new Map();
    const data = collect(form, '', paths);
    clearErrors(form);
    button.disabled = true;
    showStatus(form, 'muted', 'Saving...');

    const result = await post(`/api/admin/content/${form.dataset.section}/`, {data});
    button.disabled = false;
    if (!result.success) {
        showStatus(form, 'danger', result.error);
        showErrors(paths, result.errors ?? {});
        return;
    }

    setDirty(form, false);
    if (form.dataset.section === 'settings') {
        // Reload to show the IDs pulled out of pasted links, and the new Drive folder links on the Dashboard
        reloadOnTab(form.dataset.section);
        return;
    }
    const badge = form.querySelector('.badge');
    badge.className = 'badge text-bg-primary';
    badge.textContent = 'Edited';
    const time = new Date().toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'});
    showStatus(form, 'success', `Saved at ${time}. It can take a few seconds to show up on the site.`);
}

// Other tabs' unsaved edits still trigger the "leave page?" warning, since a reload would lose them
function reloadOnTab(sectionKey) {
    window.location.hash = sectionKey;
    window.location.reload();
}

for (const form of document.querySelectorAll('.admin-section-form')) {
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        saveSection(form);
    });
    form.addEventListener('input', () => setDirty(form, true));
    form.addEventListener('change', () => setDirty(form, true));
}

// ---------- Lists (tournaments, merch items) ----------

document.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    const form = button?.closest('.admin-section-form');
    if (!form) {
        return;
    }

    if (button.matches('[data-list-add]')) {
        const list = button.previousElementSibling;
        const template = list.querySelector(':scope > template');
        if (list.querySelectorAll(':scope > [data-item]').length >= Number(list.dataset.maxItems)) {
            showStatus(form, 'danger', `There can be at most ${list.dataset.maxItems}.`);
            return;
        }
        const item = template.content.firstElementChild.cloneNode(true);
        list.insertBefore(item, template);
        labelControls(item);
        item.querySelector('input:not([type=hidden]), textarea')?.focus();
        setDirty(form, true);
    } else if (button.matches('[data-item-move]')) {
        const item = button.closest('[data-item]');
        if (button.dataset.itemMove === '-1') {
            const previous = item.previousElementSibling;
            if (previous?.matches('[data-item]')) {
                previous.before(item);
            }
        } else {
            const next = item.nextElementSibling;
            if (next?.matches('[data-item]')) {
                next.after(item);
            }
        }
        button.focus();
        setDirty(form, true);
    } else if (button.matches('[data-item-remove]')) {
        const item = button.closest('[data-item]');
        const title = item.querySelector('[data-item-title]').textContent;
        if (confirm(`Remove "${title}"? It's only gone for good once you save.`)) {
            item.remove();
            setDirty(form, true);
        }
    }
});

// Keep each card's header in sync with its title field
document.addEventListener('input', (event) => {
    const item = event.target.closest('[data-item]');
    if (item && event.target.dataset.field === item.dataset.titleKey
        && event.target.parentElement.closest('[data-item]') === item) {
        item.querySelector('[data-item-title]').textContent = event.target.value || item.dataset.newTitle;
    }
});

// ---------- Markdown preview ----------

async function updatePreview(textarea, preview) {
    const result = await post('/api/admin/preview-markdown/', {text: textarea.value});
    // Sanitized on the server (formatting.py), the same way the public pages are
    preview.innerHTML = result.html ?? '';
}

let previewTimer;

document.addEventListener('click', (event) => {
    const button = event.target.closest('[data-markdown-preview]');
    if (!button) {
        return;
    }
    const preview = button.nextElementSibling;
    preview.hidden = !preview.hidden;
    button.textContent = preview.hidden ? 'Show preview' : 'Hide preview';
    if (!preview.hidden) {
        updatePreview(button.previousElementSibling, preview);
    }
});

document.addEventListener('input', (event) => {
    if (event.target.dataset.type !== 'markdown') {
        return;
    }
    const preview = event.target.nextElementSibling.nextElementSibling;
    if (!preview.hidden) {
        clearTimeout(previewTimer);
        previewTimer = setTimeout(() => updatePreview(event.target, preview), 400);
    }
});

// ---------- Images ----------

function canvasToBlob(canvas, type) {
    return new Promise((resolve) => canvas.toBlob(resolve, type, 0.85));
}

// Phone photos are often 5-10 MB, over Vercel's 4.5 MB upload limit, and much bigger than a web page needs.
// Big images are scaled down to MAX_IMAGE_SIDE and re-encoded before uploading.
async function prepareImage(file) {
    if (file.type === 'image/gif') {
        return file;  // Re-encoding would lose the animation
    }
    // Fails for formats the browser can't open (like HEIC outside Safari); the server then says what's allowed
    const bitmap = await createImageBitmap(file).catch(() => null);
    if (!bitmap) {
        return file;
    }
    const scale = Math.min(1, MAX_IMAGE_SIDE / Math.max(bitmap.width, bitmap.height));
    if (scale === 1 && file.size < 1.5 * 1024 * 1024) {
        return file;
    }
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(bitmap.width * scale);
    canvas.height = Math.round(bitmap.height * scale);
    canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    // WebP keeps transparency and is small. Browsers that can't make WebP hand back a PNG, so use JPEG then.
    const webp = await canvasToBlob(canvas, 'image/webp');
    return webp?.type === 'image/webp' ? webp : canvasToBlob(canvas, 'image/jpeg');
}

document.addEventListener('change', async (event) => {
    const input = event.target;
    if (!input.matches('[data-image-input]') || !input.files.length) {
        return;
    }
    const field = input.closest('.admin-field');
    const status = field.querySelector('[data-image-status]');
    const value = field.querySelector('[data-type=image]');
    const preview = field.querySelector('.admin-image-preview');
    const removeButton = field.querySelector('[data-image-remove]');

    pendingUploads++;
    input.disabled = true;
    status.className = 'small text-muted';
    status.textContent = 'Uploading...';
    try {
        const body = new FormData();
        body.append('image', await prepareImage(input.files[0]));
        const result = await post('/api/admin/upload-image/', body);
        if (!result.success) {
            throw new Error(result.error);
        }
        value.value = result.url;
        preview.src = result.url;
        preview.hidden = false;
        if (removeButton) {
            removeButton.hidden = false;
        }
        status.textContent = 'Uploaded. Save to put it on the site.';
    } catch (error) {
        status.className = 'small text-danger';
        status.textContent = error.message || 'The upload failed. Please try again.';
    } finally {
        pendingUploads--;
        input.disabled = false;
        input.value = '';
    }
});

document.addEventListener('click', (event) => {
    const button = event.target.closest('[data-image-remove]');
    if (!button) {
        return;
    }
    const field = button.closest('.admin-field');
    field.querySelector('[data-type=image]').value = '';
    field.querySelector('.admin-image-preview').hidden = true;
    field.querySelector('[data-image-status]').textContent = 'Removed. Save to take it off the site.';
    button.hidden = true;
    setDirty(button.closest('.admin-section-form'), true);
});

// ---------- Reset and restore ----------

document.addEventListener('click', async (event) => {
    const resetButton = event.target.closest('[data-reset-section]');
    if (resetButton) {
        const form = resetButton.closest('.admin-section-form');
        if (!confirm(`Reset ${form.dataset.title} to the defaults? Your saved changes stay in the History tab.`)) {
            return;
        }
        const result = await post(`/api/admin/content/${form.dataset.section}/reset/`);
        if (result.success) {
            setDirty(form, false);
            reloadOnTab(form.dataset.section);
        } else {
            showStatus(form, 'danger', result.error);
        }
        return;
    }

    const restoreButton = event.target.closest('[data-restore]');
    if (restoreButton) {
        const section = restoreButton.closest('tr').children[1].textContent;
        if (!confirm(`Put ${section} back to this version? Unsaved edits on the ${section} tab will be lost.`)) {
            return;
        }
        restoreButton.disabled = true;
        const result = await post(`/api/admin/history/${restoreButton.dataset.restore}/restore/`);
        if (result.success) {
            const form = document.querySelector(`[data-section="${result.section}"]`);
            setDirty(form, false);
            reloadOnTab(result.section);
        } else {
            alert(result.error);
            restoreButton.disabled = false;
        }
    }
});

// ---------- Tabs ----------

// Remember the open tab in the address (#signup for #tab-signup), so reloading or sharing the link opens the
// same one. Not the pane's own id, or the browser would scroll down to it and hide the tabs.
for (const tab of document.querySelectorAll('.admin-tabs [data-bs-toggle=tab]')) {
    tab.addEventListener('shown.bs.tab', () => {
        history.replaceState(null, '', tab.dataset.bsTarget.replace('#tab-', '#'));
    });
}

const tabFromHash = window.location.hash
    && document.querySelector(`[data-bs-target="#tab-${CSS.escape(window.location.hash.slice(1))}"]`);
if (tabFromHash) {
    bootstrap.Tab.getOrCreateInstance(tabFromHash).show();
}

for (const time of document.querySelectorAll('time[datetime]')) {
    time.textContent = new Date(time.dateTime).toLocaleString([], {dateStyle: 'medium', timeStyle: 'short'});
}

labelControls(document);
