// Merch order form: one line per item, each showing the right sizes for its item. "Add another item" copies the
// first line, and each card's Order button puts its item in an empty line (adding one if needed).

const linesContainer = document.getElementById('merch-lines');
const addButton = document.getElementById('merch-add-line');

function updateSizes(line) {
    const itemSelect = line.querySelector('.merch-item');
    const sizeSelect = line.querySelector('.merch-size');
    const sizes = JSON.parse(itemSelect.selectedOptions[0]?.dataset.sizes || '[]');
    // Keep only the "Pick a size" placeholder, then add this item's sizes
    sizeSelect.length = 1;
    sizeSelect.selectedIndex = 0;
    for (const size of sizes) {
        sizeSelect.add(new Option(size, size));
    }
    // One-size items skip the question entirely, so it isn't required for them
    line.querySelector('.merch-size-group').hidden = sizes.length === 0;
    sizeSelect.required = sizes.length > 0;
}

function getLines() {
    return [...linesContainer.querySelectorAll('.merch-line')];
}

// Numbers the screen reader labels and hides the remove buttons when there's only one line left
function refreshLines() {
    const lines = getLines();
    lines.forEach((line, index) => {
        const suffix = lines.length > 1 ? ` ${index + 1}` : '';
        line.querySelector('.merch-item').setAttribute('aria-label', `Item${suffix}`);
        line.querySelector('.merch-size').setAttribute('aria-label', `Size${suffix}`);
        line.querySelector('[name=quantity]').setAttribute('aria-label', `Quantity${suffix}`);
        line.querySelector('.merch-remove-line').setAttribute('aria-label', `Remove item${suffix}`);
        line.querySelector('.merch-remove-line').hidden = lines.length === 1;
    });
    addButton.hidden = lines.length >= Number(linesContainer.dataset.maxLines);
}

function addLine() {
    const line = getLines()[0].cloneNode(true);
    line.querySelector('.merch-item').selectedIndex = 0;
    line.querySelector('[name=quantity]').value = 1;
    updateSizes(line);
    linesContainer.append(line);
    refreshLines();
    return line;
}

// Picks the item in a line and moves focus to the next thing to fill in
function chooseItem(line, itemName) {
    line.querySelector('.merch-item').value = itemName;
    updateSizes(line);
    const sizeSelect = line.querySelector('.merch-size');
    (sizeSelect.required ? sizeSelect : line.querySelector('[name=quantity]')).focus({preventScroll: true});
}

// The order form is left out when there are no items
if (linesContainer) {
    // Listeners go on the container so lines added later are covered too
    linesContainer.addEventListener('change', (event) => {
        if (event.target.matches('.merch-item')) {
            updateSizes(event.target.closest('.merch-line'));
        }
    });
    linesContainer.addEventListener('click', (event) => {
        const removeButton = event.target.closest('.merch-remove-line');
        if (removeButton) {
            removeButton.closest('.merch-line').remove();
            refreshLines();
            getLines()[0].querySelector('.merch-item').focus();
        }
    });

    addButton.addEventListener('click', () => {
        if (addButton.hidden) {
            return;
        }
        addLine().querySelector('.merch-item').focus();
    });

    // form.reset() after a successful send resets the values, but the extra lines and sizes need clearing by hand
    linesContainer.closest('form').addEventListener('reset', () => setTimeout(() => {
        getLines().slice(1).forEach((line) => line.remove());
        updateSizes(getLines()[0]);
        refreshLines();
    }));

    for (const button of document.querySelectorAll('.merch-order-button')) {
        button.addEventListener('click', () => {
            const emptyLine = getLines().find((line) => !line.querySelector('.merch-item').value);
            if (emptyLine) {
                chooseItem(emptyLine, button.dataset.item);
            } else if (!addButton.hidden) {
                chooseItem(addLine(), button.dataset.item);
            }
            // At the line limit there's nowhere to put it, so the button just scrolls to the form
        });
    }

    refreshLines();
}
