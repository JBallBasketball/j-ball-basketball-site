// Parallax scrolling for elements with a data-parallax-bg attribute: the element's
// background image is moved onto a taller layer behind it that scrolls at a slower speed.

const parallaxLayers = [];

for (const element of document.querySelectorAll('[data-parallax-bg]')) {
    const layer = document.createElement('div');
    Object.assign(layer.style, {
        backgroundImage: element.style.backgroundImage,
        backgroundSize: 'cover',
        backgroundPosition: 'center',
        position: 'absolute',
        height: '200%',
        width: '100%',
        top: 0,
        left: 0,
        zIndex: -100,
    });
    element.appendChild(layer);
    Object.assign(element.style, {position: 'relative', background: 'transparent', overflow: 'hidden'});
    parallaxLayers.push(layer);
}

let parallaxFrame;

function updateParallax() {
    cancelAnimationFrame(parallaxFrame);
    parallaxFrame = requestAnimationFrame(() => {
        for (const layer of parallaxLayers) {
            const rect = layer.parentNode.getBoundingClientRect();
            if (rect.bottom <= 0 || rect.top >= window.innerHeight) {
                continue;
            }
            const progress = Math.max(rect.bottom, 0) / (window.innerHeight + rect.height);
            layer.style.transform = `translate3d(0, ${-50 * progress}%, 0)`;
        }
    });
}

if (parallaxLayers.length) {
    window.addEventListener('scroll', updateParallax);
    window.addEventListener('resize', updateParallax);
    updateParallax();
}
