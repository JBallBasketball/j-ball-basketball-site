// Builds a card (with a photo gallery modal) for each event from /api/get-all-events/

const photoCardContainer = document.getElementById('photo-card-container');
const photoCardTemplate = document.getElementById('photo-card-template');

function renderEventCard(eventData, index) {
    const card = photoCardTemplate.content.cloneNode(true);

    card.querySelector('.event-cover').src = eventData.cover;
    card.querySelector('.event-date').textContent = eventData.date;
    card.querySelector('.event-title').textContent = eventData.title;
    card.querySelector('.event-desc').textContent = eventData.desc;

    const modalId = `event-modal-${index}`;
    card.querySelector('.modal').id = modalId;
    card.querySelector('[data-bs-toggle=modal]').dataset.bsTarget = `#${modalId}`;
    card.querySelector('.modal-title').textContent = `${eventData.title} - ${eventData.date}`;

    const gallery = card.querySelector('.event-photos');
    for (const photo of eventData.photos) {
        const column = document.createElement('div');
        column.className = 'col';
        const link = document.createElement('a');
        link.href = photo;
        const img = document.createElement('img');
        img.className = 'img-fluid';
        img.src = photo;
        img.alt = '';
        img.loading = 'lazy';
        link.appendChild(img);
        column.appendChild(link);
        gallery.appendChild(column);
    }

    photoCardContainer.appendChild(card);
}

async function loadEvents() {
    const response = await fetch('/api/get-all-events/');
    if (!response.ok) {
        throw new Error(`Failed fetching event data! ${response.status}`);
    }
    const events = await response.json();

    events.forEach(renderEventCard);

    if (events.length === 0) {
        const message = document.createElement('p');
        message.innerText = photoCardContainer.dataset.emptyMessage;
        message.classList.add('text-center');
        photoCardContainer.appendChild(message);
        photoCardContainer.classList.add('d-flex', 'justify-content-center', 'align-items-center');
    }

    // Open gallery photos in a full-screen lightbox. Google Drive photo links have no file
    // extension, so the default filter (which looks for .jpg/.png/etc.) has to be overridden.
    baguetteBox.run('.event-photos', {filter: /.*/});
}

loadEvents().catch(console.error);
