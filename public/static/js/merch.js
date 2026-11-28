// Merch order form: shows the right sizes for the picked item, and lets each card's Order button pick its item

const itemSelect = document.getElementById('merch-item');
const sizeGroup = document.getElementById('merch-size-group');
const sizeSelect = document.getElementById('merch-size');

function updateSizes() {
    const sizes = JSON.parse(itemSelect.selectedOptions[0]?.dataset.sizes || '[]');
    // Keep only the "Pick a size" placeholder, then add this item's sizes
    sizeSelect.length = 1;
    sizeSelect.selectedIndex = 0;
    for (const size of sizes) {
        sizeSelect.add(new Option(size, size));
    }
    // One-size items skip the question entirely, so it isn't required for them
    sizeGroup.hidden = sizes.length === 0;
    sizeSelect.required = sizes.length > 0;
}

// The order form is left out when there are no items
if (itemSelect) {
    itemSelect.addEventListener('change', updateSizes);
    // form.reset() after a successful send puts the item back to "Pick an item", so the sizes need resetting too
    itemSelect.form.addEventListener('reset', () => setTimeout(updateSizes));

    for (const button of document.querySelectorAll('.merch-order-button')) {
        button.addEventListener('click', () => {
            itemSelect.value = button.dataset.item;
            updateSizes();
        });
    }
}
