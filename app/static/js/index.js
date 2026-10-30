// Loads sponsor logos into the "Thanks to our sponsors!" section

async function loadSponsors() {
    const section = document.getElementById('sponsors-section');
    const template = document.getElementById('sponsor-template');

    const response = await fetch('/api/get-sponsors/');
    if (!response.ok) {
        throw new Error(`Failed fetching sponsors! ${response.status}`);
    }

    for (const sponsor of await response.json()) {
        const item = template.content.cloneNode(true);
        const img = item.querySelector('img');
        img.src = sponsor.src;
        img.alt = sponsor.alt;
        section.appendChild(item);
    }
}

loadSponsors().catch(console.error);
