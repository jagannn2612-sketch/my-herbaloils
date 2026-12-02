const state = {
  products: [],
  category: "All",
  search: "",
  cart: JSON.parse(localStorage.getItem("herbaloils_cart") || "[]"),
};

const els = {
  productGrid: document.getElementById("productGrid"),
  categoryPills: document.getElementById("categoryPills"),
  searchInput: document.getElementById("searchInput"),
  cartBadge: document.getElementById("cartBadge"),
  cartDrawer: document.getElementById("cartDrawer"),
  cartBackdrop: document.getElementById("cartBackdrop"),
  openCartBtn: document.getElementById("openCartBtn"),
  closeCartBtn: document.getElementById("closeCartBtn"),
  cartItemsContainer: document.getElementById("cartItemsContainer"),
  cartSubtotal: document.getElementById("cartSubtotal"),
  shippingHint: document.getElementById("shippingHint"),
  proceedCheckoutBtn: document.getElementById("proceedCheckoutBtn"),
  checkoutModal: document.getElementById("checkoutModal"),
  closeCheckoutBtn: document.getElementById("closeCheckoutBtn"),
  checkoutForm: document.getElementById("checkoutForm"),
  checkoutItemsList: document.getElementById("checkoutItemsList"),
  coSubtotal: document.getElementById("coSubtotal"),
  coShipping: document.getElementById("coShipping"),
  coTax: document.getElementById("coTax"),
  coTotal: document.getElementById("coTotal"),
  checkoutError: document.getElementById("checkoutError"),
  payNowBtn: document.getElementById("payNowBtn"),
  orderConfirmation: document.getElementById("orderConfirmation"),
  receiptDetails: document.getElementById("receiptDetails"),
  continueShoppingBtn: document.getElementById("continueShoppingBtn"),
  trackModal: document.getElementById("trackModal"),
  openTrackModalBtn: document.getElementById("openTrackModalBtn"),
  heroTrackBtn: document.getElementById("heroTrackBtn"),
  closeTrackBtn: document.getElementById("closeTrackBtn"),
  trackForm: document.getElementById("trackForm"),
  trackOrderInput: document.getElementById("trackOrderInput"),
  trackResult: document.getElementById("trackResult"),
};

function saveCart() {
  localStorage.setItem("herbaloils_cart", JSON.stringify(state.cart));
}

function money(val) {
  return `$${Number(val).toFixed(2)}`;
}

async function loadProducts() {
  const params = new URLSearchParams();
  if (state.category !== "All") params.set("category", state.category);
  if (state.search.trim()) params.set("q", state.search.trim());

  const res = await fetch(`/api/products?${params.toString()}`);
  const data = await res.json();
  state.products = data.products || [];
  renderProducts();
}

function renderProducts() {
  if (!state.products.length) {
    els.productGrid.innerHTML = `<p style="color:var(--muted)">No herbal oils matched your search.</p>`;
    return;
  }

  els.productGrid.innerHTML = state.products
    .map(
      (p) => `
      <article class="product-card">
        <div class="product-img-wrap">
          <img src="${p.image_url}" alt="${p.name}" loading="lazy" />
          ${p.badge ? `<span class="product-badge">${p.badge}</span>` : ""}
        </div>
        <div class="product-body">
          <div class="product-meta">
            <span>${p.category}</span>
            <span>${p.volume} &bull; ${p.stock} in stock</span>
          </div>
          <h3 class="product-title">${p.name}</h3>
          <p class="product-desc">${p.short_desc}</p>
          <div class="product-footer">
            <div class="price-wrap">
              <span class="price-current">${money(p.price)}</span>
              ${p.original_price ? `<span class="price-old">${money(p.original_price)}</span>` : ""}
            </div>
            <button
              type="button"
              class="add-btn"
              onclick="addToCart(${p.id})"
              ${p.stock <= 0 ? "disabled" : ""}
            >
              ${p.stock <= 0 ? "Sold Out" : "+ Add to Cart"}
            </button>
          </div>
        </div>
      </article>
    `
    )
    .join("");
}

window.addToCart = function (productId) {
  const product = state.products.find((p) => p.id === productId);
  if (!product || product.stock <= 0) return;

  const existing = state.cart.find((item) => item.product_id === productId);
  if (existing) {
    if (existing.quantity < product.stock) existing.quantity += 1;
  } else {
    state.cart.push({
      product_id: product.id,
      name: product.name,
      price: product.price,
      image_url: product.image_url,
      volume: product.volume,
      quantity: 1,
    });
  }
  saveCart();
  renderCart();
  openCart();
};

window.updateCartQty = function (productId, delta) {
  const item = state.cart.find((i) => i.product_id === productId);
  if (!item) return;
  item.quantity += delta;
  if (item.quantity <= 0) {
    state.cart = state.cart.filter((i) => i.product_id !== productId);
  }
  saveCart();
  renderCart();
};

function renderCart() {
  const totalQty = state.cart.reduce((sum, i) => sum + i.quantity, 0);
  const subtotal = state.cart.reduce((sum, i) => sum + i.price * i.quantity, 0);

  els.cartBadge.textContent = totalQty;
  els.cartSubtotal.textContent = money(subtotal);
  els.proceedCheckoutBtn.disabled = state.cart.length === 0;

  if (subtotal >= 50) {
    els.shippingHint.textContent = "You unlocked FREE shipping!";
  } else if (subtotal > 0) {
    els.shippingHint.textContent = `Add ${money(50 - subtotal)} more for free shipping`;
  } else {
    els.shippingHint.textContent = "Free shipping on orders over $50";
  }

  if (!state.cart.length) {
    els.cartItemsContainer.innerHTML = `<p style="color:var(--muted);text-align:center;margin-top:40px;">Your cart is empty.</p>`;
    return;
  }

  els.cartItemsContainer.innerHTML = state.cart
    .map(
      (item) => `
      <div class="cart-item">
        <img src="${item.image_url}" alt="${item.name}" />
        <div class="cart-item-info">
          <h4>${item.name}</h4>
          <div style="font-size:0.8rem;color:var(--muted)">${item.volume} &bull; ${money(item.price)}</div>
          <div class="qty-controls">
            <button type="button" class="qty-btn" onclick="updateCartQty(${item.product_id}, -1)">-</button>
            <span>${item.quantity}</span>
            <button type="button" class="qty-btn" onclick="updateCartQty(${item.product_id}, 1)">+</button>
          </div>
        </div>
        <strong>${money(item.price * item.quantity)}</strong>
      </div>
    `
    )
    .join("");
}

function openCart() {
  els.cartDrawer.classList.add("open");
  els.cartBackdrop.classList.add("open");
}

function closeCart() {
  els.cartDrawer.classList.remove("open");
  els.cartBackdrop.classList.remove("open");
}

function openCheckout() {
  closeCart();
  els.checkoutForm.classList.remove("hidden");
  els.orderConfirmation.classList.add("hidden");
  els.checkoutError.classList.add("hidden");

  const subtotal = state.cart.reduce((s, i) => s + i.price * i.quantity, 0);
  const shipping = subtotal >= 50 ? 0 : 4.99;
  const tax = subtotal * 0.05;
  const total = subtotal + shipping + tax;

  els.checkoutItemsList.innerHTML = state.cart
    .map(
      (i) => `
      <div class="co-item">
        <span>${i.name} &times; ${i.quantity}</span>
        <span>${money(i.price * i.quantity)}</span>
      </div>
    `
    )
    .join("");

  els.coSubtotal.textContent = money(subtotal);
  els.coShipping.textContent = shipping === 0 ? "FREE" : money(shipping);
  els.coTax.textContent = money(tax);
  els.coTotal.textContent = money(total);
  els.checkoutModal.classList.add("open");
}

function switchPaymentFields(method) {
  document.querySelectorAll(".pm-option").forEach((opt) => {
    const input = opt.querySelector("input");
    opt.classList.toggle("selected", input.value === method);
  });

  document.getElementById("paymentFieldsCard").classList.toggle("hidden", method !== "card");
  document.getElementById("paymentFieldsUpi").classList.toggle("hidden", method !== "upi");
  document.getElementById("paymentFieldsNetbanking").classList.toggle("hidden", method !== "netbanking");
  document.getElementById("paymentFieldsCod").classList.toggle("hidden", method !== "cod");

  els.payNowBtn.textContent = method === "cod" ? "Place COD Order" : "Pay & Place Order";
}

// Event Listeners
els.categoryPills.addEventListener("click", (e) => {
  const btn = e.target.closest(".pill");
  if (!btn) return;
  document.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
  btn.classList.add("active");
  state.category = btn.dataset.category;
  loadProducts();
});

els.searchInput.addEventListener("input", (e) => {
  state.search = e.target.value;
  loadProducts();
});

els.openCartBtn.addEventListener("click", openCart);
els.closeCartBtn.addEventListener("click", closeCart);
els.cartBackdrop.addEventListener("click", closeCart);
els.proceedCheckoutBtn.addEventListener("click", openCheckout);
els.closeCheckoutBtn.addEventListener("click", () => els.checkoutModal.classList.remove("open"));
els.continueShoppingBtn.addEventListener("click", () => els.checkoutModal.classList.remove("open"));

document.getElementById("paymentMethodGroup").addEventListener("change", (e) => {
  if (e.target.name === "payment_method") {
    switchPaymentFields(e.target.value);
  }
});

els.checkoutForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  els.checkoutError.classList.add("hidden");
  els.payNowBtn.disabled = true;
  els.payNowBtn.textContent = "Processing Payment...";

  const formData = new FormData(els.checkoutForm);
  const paymentMethod = formData.get("payment_method");

  const customer = {
    name: formData.get("name"),
    email: formData.get("email"),
    phone: formData.get("phone"),
    address: formData.get("address"),
    city: formData.get("city"),
    postal_code: formData.get("postal_code"),
  };

  try {
    const orderRes = await fetch("/api/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        customer,
        payment_method: paymentMethod,
        items: state.cart.map((i) => ({ product_id: i.product_id, quantity: i.quantity })),
      }),
    });
    const orderData = await orderRes.json();
    if (!orderRes.ok) throw new Error(orderData.error || "Could not create order.");

    const paymentDetails = {
      card_number: document.getElementById("cardNumber").value,
      expiry: document.getElementById("cardExpiry").value,
      cvv: document.getElementById("cardCvv").value,
      upi_id: document.getElementById("upiId").value,
      bank: document.getElementById("bankSelect").value,
    };

    const payRes = await fetch("/api/payments/confirm", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        order_number: orderData.order_number,
        payment_method: paymentMethod,
        payment_details: paymentDetails,
      }),
    });
    const payData = await payRes.json();
    if (!payRes.ok) throw new Error(payData.error || "Payment failed.");

    const confirmed = payData.order;
    els.checkoutForm.classList.add("hidden");
    els.orderConfirmation.classList.remove("hidden");
    els.receiptDetails.innerHTML = `
      <div><strong>Order Number:</strong> ${confirmed.order_number}</div>
      <div><strong>Transaction ID:</strong> ${confirmed.transaction_id}</div>
      <div><strong>Payment Status:</strong> ${confirmed.payment_status.toUpperCase()}</div>
      <div><strong>Amount:</strong> ${money(confirmed.total_amount)}</div>
      <div><strong>Delivering To:</strong> ${confirmed.customer_name}, ${confirmed.shipping_address}, ${confirmed.city}</div>
    `;

    state.cart = [];
    saveCart();
    renderCart();
    loadProducts();
  } catch (err) {
    els.checkoutError.textContent = err.message;
    els.checkoutError.classList.remove("hidden");
  } finally {
    els.payNowBtn.disabled = false;
    switchPaymentFields(paymentMethod);
  }
});

// Track Order Modal
function openTrackModal() {
  els.trackResult.classList.add("hidden");
  els.trackModal.classList.add("open");
}
els.openTrackModalBtn.addEventListener("click", openTrackModal);
els.heroTrackBtn.addEventListener("click", openTrackModal);
els.closeTrackBtn.addEventListener("click", () => els.trackModal.classList.remove("open"));

els.trackForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const num = els.trackOrderInput.value.trim();
  if (!num) return;

  const res = await fetch(`/api/orders/${encodeURIComponent(num)}`);
  const data = await res.json();
  els.trackResult.classList.remove("hidden");

  if (!res.ok) {
    els.trackResult.innerHTML = `<span style="color:var(--danger)">${data.error}</span>`;
    return;
  }

  const o = data.order;
  els.trackResult.innerHTML = `
    <div><strong>Order:</strong> ${o.order_number}</div>
    <div><strong>Status:</strong> <span style="text-transform:uppercase;color:var(--primary);font-weight:700">${o.order_status}</span></div>
    <div><strong>Payment:</strong> ${o.payment_status} (${o.payment_method.toUpperCase()})</div>
    <div><strong>Total:</strong> ${money(o.total_amount)}</div>
  `;
});

// Init
loadProducts();
renderCart();
