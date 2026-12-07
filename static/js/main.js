// Green Nest JavaScript Helpers
document.addEventListener('DOMContentLoaded', function () {
  console.log('🌿 Green Nest loaded');

  // Checkout page: Calculate delivery fee when district or delivery zone changes
  const zoneSelect = document.querySelector('select[name="delivery_zone"]');
  const districtInput = document.querySelector('input[name="delivery_district"]');
  const shippingFeeText = document.getElementById('shippingFeeText');
  const grandTotalText = document.getElementById('grandTotalText');

  function updateDeliveryFee() {
    if (!zoneSelect) return;
    const selectedOption = zoneSelect.options[zoneSelect.selectedIndex];
    if (selectedOption && selectedOption.value) {
      // Find fee from text (e.g. "Kampala City (Central Region)") or AJAX
      const district = districtInput ? districtInput.value.trim() : '';
      fetch(`/delivery/fee/?district=${encodeURIComponent(district)}`)
        .then(response => response.json())
        .then(data => {
          if (data && data.fee !== undefined) {
            const fee = data.fee;
            if (shippingFeeText) shippingFeeText.textContent = `UGX ${fee.toLocaleString()}`;
            // Update total
            const subtotalElem = document.querySelector('span.fw-semibold');
            if (subtotalElem && grandTotalText) {
              const subtotal = parseInt(subtotalElem.textContent.replace(/[^0-9]/g, '')) || 0;
              grandTotalText.textContent = `UGX ${(subtotal + fee).toLocaleString()}`;
            }
          }
        })
        .catch(err => console.error('Error fetching delivery fee:', err));
    }
  }

  if (zoneSelect) {
    zoneSelect.addEventListener('change', updateDeliveryFee);
  }
  if (districtInput) {
    districtInput.addEventListener('blur', updateDeliveryFee);
  }

  // Auto-dismiss alert banners after 6 seconds
  const alerts = document.querySelectorAll('.alert-dismissible');
  alerts.forEach(function (alert) {
    setTimeout(function () {
      const bsAlert = new bootstrap.Alert(alert);
      bsAlert.close();
    }, 6000);
  });
});
