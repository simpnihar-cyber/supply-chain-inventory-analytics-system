// Frontend utilities for Purchase Order total calculation and ML supplier reliability helper

document.addEventListener("DOMContentLoaded", function () {
  // Auto-fill unit price and calculate total cost on Purchase Orders page
  const productSelect = document.getElementById("poProductSelect");
  const qtyInput = document.getElementById("poQuantity");
  const priceInput = document.getElementById("poUnitPrice");
  const totalDisplay = document.getElementById("poTotalDisplay");

  function updatePOTotal() {
    if (!qtyInput || !priceInput || !totalDisplay) return;
    const qty = parseFloat(qtyInput.value) || 0;
    const price = parseFloat(priceInput.value) || 0;
    const total = Math.max(0, qty * price);
    totalDisplay.value = "INR " + total.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  if (productSelect && priceInput) {
    productSelect.addEventListener("change", function () {
      const selected = productSelect.options[productSelect.selectedIndex];
      const defaultPrice = selected ? selected.getAttribute("data-price") : "";
      if (defaultPrice) {
        priceInput.value = defaultPrice;
      }
      updatePOTotal();
    });
  }

  if (qtyInput) qtyInput.addEventListener("input", updatePOTotal);
  if (priceInput) priceInput.addEventListener("input", updatePOTotal);
  updatePOTotal();

  // Auto-fill supplier reliability on ML Prediction page
  const mlSupplierSelect = document.getElementById("mlSupplierSelect");
  const mlReliabilityInput = document.getElementById("mlReliabilityInput");
  if (mlSupplierSelect && mlReliabilityInput) {
    mlSupplierSelect.addEventListener("change", function () {
      const selected = mlSupplierSelect.options[mlSupplierSelect.selectedIndex];
      const rel = selected ? selected.getAttribute("data-reliability") : "";
      if (rel) {
        mlReliabilityInput.value = rel;
      }
    });
  }
});
