// Fills the standings table from the standings Google Sheet

async function fetchJSON(url) {
    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`Failed fetching ${url}! ${response.status}`);
    }
    return response.json();
}

async function loadStandings() {
    const headers = await fetchJSON('/api/standings-headers/');
    const headerRow = document.getElementById('standings-header-row');
    for (const header of headers) {
        const th = document.createElement('th');
        th.textContent = header;
        headerRow.appendChild(th);
    }

    const standings = await fetchJSON('/api/standings-data/');
    const body = document.getElementById('standings-container');
    standings.forEach((team, index) => {
        const row = document.createElement('tr');
        const rank = document.createElement('th');
        rank.scope = 'row';
        rank.textContent = index + 1;
        row.appendChild(rank);
        for (const header of headers) {
            const td = document.createElement('td');
            td.textContent = team[header];
            row.appendChild(td);
        }
        body.appendChild(row);
    });

    document.getElementById('loading-div').remove();
}

loadStandings().catch((error) => {
    console.error(error);
    document.getElementById('loading-div').innerHTML =
        '<p class="lead">Standings couldn\'t be loaded. Please try again later.</p>';
});
