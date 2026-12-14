/**
 * Handloom Heritage - Interactive Storefront Enhancements
 */
document.addEventListener('DOMContentLoaded', function () {
  // Product Detail Gallery Thumbnail Switcher
  const mainImage = document.getElementById('mainSareeImage');
  const thumbButtons = document.querySelectorAll('.hh-thumb-btn');

  if (mainImage && thumbButtons.length > 0) {
    thumbButtons.forEach((btn) => {
      btn.addEventListener('click', function () {
        const nextSrc = this.getAttribute('data-image-src');
        const nextAlt = this.getAttribute('data-image-alt');
        if (nextSrc) {
          mainImage.src = nextSrc;
          if (nextAlt) {
            mainImage.alt = nextAlt;
          }
          thumbButtons.forEach((b) => b.classList.remove('active'));
          this.classList.add('active');
        }
      });
    });
  }

  // Quantity Selector (+/- buttons on Product Details)
  const qtyInput = document.getElementById('productQuantityInput');
  const qtyMinus = document.getElementById('qtyMinusBtn');
  const qtyPlus = document.getElementById('qtyPlusBtn');

  if (qtyInput && qtyMinus && qtyPlus) {
    const maxStock = parseInt(qtyInput.getAttribute('max') || '1', 10);

    qtyMinus.addEventListener('click', function () {
      const current = parseInt(qtyInput.value || '1', 10);
      if (current > 1) {
        qtyInput.value = current - 1;
      }
    });

    qtyPlus.addEventListener('click', function () {
      const current = parseInt(qtyInput.value || '1', 10);
      if (current < maxStock) {
        qtyInput.value = current + 1;
      }
    });
  }

  // Auto-dismiss alerts cleanly after 6 seconds
  const autoAlerts = document.querySelectorAll('.alert-dismissible');
  autoAlerts.forEach((alertEl) => {
    setTimeout(() => {
      if (window.bootstrap && window.bootstrap.Alert) {
        const bsAlert = window.bootstrap.Alert.getOrCreateInstance(alertEl);
        bsAlert.close();
      }
    }, 6000);
  });
});
