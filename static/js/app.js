const state = {
  products: [],
  category: "All",
  search: "",
  cart: JSON.parse(localStorage.getItem("herbaloils_cart") || "[]"),
  user: null,
  appliedCoupon: null,
  discount: 0,
  shippingOverride: null,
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
  renderFeaturedSwiper();
}

function renderFeaturedSwiper() {
  const wrapper = document.getElementById("featuredSwiperWrapper");
  if (!wrapper || !state.products.length || wrapper.dataset.loaded) return;
  wrapper.dataset.loaded = "1";
  wrapper.innerHTML = state.products.slice(0, 6).map(p => `
    <div class="swiper-slide" style="background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:14px;display:flex;align-items:center;gap:14px;">
      <img src="${p.image_url}" alt="${p.name}" style="width:78px;height:78px;border-radius:12px;object-fit:cover;" />
      <div style="flex:1;min-width:0;">
        <div style="font-size:0.75rem;color:var(--primary);">${p.badge || p.category}</div>
        <div style="font-weight:700;font-size:0.92rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${p.name}</div>
        <div style="color:var(--primary);font-weight:700;">${money(p.price)}</div>
      </div>
    </div>
  `).join("");
  if (window.Swiper) {
    new window.Swiper(".featuredSwiper", {
      slidesPerView: 1,
      spaceBetween: 16,
      autoplay: { delay: 2800, disableOnInteraction: false },
      pagination: { el: ".swiper-pagination", clickable: true },
      breakpoints: { 640: { slidesPerView: 2 }, 1024: { slidesPerView: 3 } },
    });
  }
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
  if (!state.user) {
    alert("Please sign in with your email first to add products to your cart.");
    window.location.href = "/account";
    return;
  }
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

function updateCheckoutTotals() {
  const subtotal = state.cart.reduce((s, i) => s + i.price * i.quantity, 0);
  const baseShipping = subtotal >= 50 ? 0 : 4.99;
  const shipping = state.shippingOverride !== null ? state.shippingOverride : baseShipping;
  const taxable = Math.max(0, subtotal - state.discount);
  const tax = taxable * 0.05;
  const total = taxable + shipping + tax;

  els.coSubtotal.textContent = money(subtotal);
  const discRow = document.getElementById("coDiscountRow");
  if (state.discount > 0) {
    discRow.classList.remove("hidden");
    document.getElementById("coDiscount").textContent = `-${money(state.discount)}`;
  } else {
    discRow.classList.add("hidden");
  }
  els.coShipping.textContent = shipping === 0 ? "FREE" : money(shipping);
  els.coTax.textContent = money(tax);
  els.coTotal.textContent = money(total);
}

async function openCheckout() {
  closeCart();
  state.appliedCoupon = null;
  state.discount = 0;
  state.shippingOverride = null;
  const couponMsg = document.getElementById("couponMsg");
  if (couponMsg) couponMsg.textContent = "";
  const couponInput = document.getElementById("couponInput");
  if (couponInput) couponInput.value = "";

  els.checkoutForm.classList.remove("hidden");
  els.orderConfirmation.classList.add("hidden");
  els.checkoutError.classList.add("hidden");

  // Auto-fill logged-in user's details and saved address
  try {
    const meRes = await fetch("/api/auth/me");
    const meData = await meRes.json();
    if (meData.user) {
      const u = meData.user;
      const form = els.checkoutForm;
      if (u.name && !form.name.value) form.name.value = u.name;
      if (u.email && !form.email.value) form.email.value = u.email;
      if (u.phone && !form.phone.value) form.phone.value = u.phone;
      if (u.addresses && u.addresses.length > 0) {
        const lastAddr = u.addresses[u.addresses.length - 1];
        if (!form.address.value) form.address.value = lastAddr.address || "";
        if (!form.city.value) form.city.value = lastAddr.city || "";
        if (!form.postal_code.value) form.postal_code.value = lastAddr.postal_code || "";
      }
    }
  } catch (_) {}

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

  updateCheckoutTotals();
  els.checkoutModal.classList.add("open");
}

function switchPaymentFields(method) {
  document.querySelectorAll(".pm-option").forEach((opt) => {
    const input = opt.querySelector("input");
    opt.classList.toggle("selected", input.value === method);
  });

  const rzpBox = document.getElementById("paymentFieldsRazorpay");
  const codBox = document.getElementById("paymentFieldsCod");
  if (rzpBox) rzpBox.classList.toggle("hidden", method !== "razorpay");
  if (codBox) codBox.classList.toggle("hidden", method !== "cod");

  els.payNowBtn.textContent = method === "cod" ? "Place COD Order" : "Pay with Razorpay";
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

els.searchInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    state.search = e.target.value;
    loadProducts();
    document.getElementById("catalog").scrollIntoView({ behavior: "smooth" });
  }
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
        coupon_code: state.appliedCoupon,
        items: state.cart.map((i) => ({ product_id: i.product_id, quantity: i.quantity })),
      }),
    });
    const orderData = await orderRes.json();
    if (!orderRes.ok) throw new Error(orderData.error || "Could not create order.");

    let confirmed;
    if (paymentMethod === "razorpay") {
      const rzpCreateRes = await fetch("/api/payments/razorpay/create-order", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ order_number: orderData.order_number }),
      });
      const rzpData = await rzpCreateRes.json();
      if (!rzpCreateRes.ok) throw new Error(rzpData.error || "Could not initialize Razorpay.");

      if (rzpData.mode === "live_razorpay" && window.Razorpay) {
        confirmed = await new Promise((resolve, reject) => {
          const rzp = new window.Razorpay({
            key: rzpData.key_id,
            amount: rzpData.amount,
            currency: rzpData.currency,
            name: "HERBAGLOW",
            description: `Order ${orderData.order_number}`,
            order_id: rzpData.razorpay_order_id,
            prefill: { name: customer.name, email: customer.email, contact: customer.phone },
            handler: async (response) => {
              const vRes = await fetch("/api/payments/razorpay/verify", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  order_number: orderData.order_number,
                  razorpay_order_id: response.razorpay_order_id,
                  razorpay_payment_id: response.razorpay_payment_id,
                  razorpay_signature: response.razorpay_signature,
                }),
              });
              const vData = await vRes.json();
              if (!vRes.ok) return reject(new Error(vData.error || "Verification failed."));
              resolve(vData.order);
            },
            modal: { ondismiss: () => reject(new Error("Payment cancelled by user.")) },
          });
          rzp.open();
        });
      } else {
        const vRes = await fetch("/api/payments/razorpay/verify", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            order_number: orderData.order_number,
            razorpay_order_id: rzpData.razorpay_order_id,
          }),
        });
        const vData = await vRes.json();
        if (!vRes.ok) throw new Error(vData.error || "Razorpay verification failed.");
        confirmed = vData.order;
      }
    } else {
      const payRes = await fetch("/api/payments/confirm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          order_number: orderData.order_number,
          payment_method: paymentMethod,
          payment_details: {},
        }),
      });
      const payData = await payRes.json();
      if (!payRes.ok) throw new Error(payData.error || "Payment failed.");
      confirmed = payData.order;
    }
    state.cart = [];
    saveCart();
    renderCart();
    window.location.href = `/order-success/${encodeURIComponent(confirmed.order_number)}`;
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

document.getElementById("applyCouponBtn").addEventListener("click", async () => {
  const code = document.getElementById("couponInput").value.trim();
  const msgEl = document.getElementById("couponMsg");
  const subtotal = state.cart.reduce((s, i) => s + i.price * i.quantity, 0);
  const res = await fetch("/api/coupons/validate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, subtotal }),
  });
  const data = await res.json();
  if (!res.ok) {
    state.appliedCoupon = null;
    state.discount = 0;
    state.shippingOverride = null;
    msgEl.style.color = "var(--danger)";
    msgEl.textContent = data.error;
  } else {
    state.appliedCoupon = data.code;
    state.discount = data.discount;
    state.shippingOverride = data.shipping_fee;
    msgEl.style.color = "var(--success)";
    msgEl.textContent = `Applied ${data.code}: ${data.label}`;
  }
  updateCheckoutTotals();
});

// Colourful floating click animation
document.addEventListener("click", (e) => {
  const colors = ["#0f766e", "#f59e0b", "#ec4899", "#10b981", "#8b5cf6", "#ef4444"];
  for (let i = 0; i < 8; i++) {
    const dot = document.createElement("span");
    dot.className = "click-sparkle";
    const angle = (Math.PI * 2 * i) / 8;
    const dist = 28 + Math.random() * 28;
    dot.style.left = `${e.clientX - 6}px`;
    dot.style.top = `${e.clientY - 6}px`;
    dot.style.background = colors[i % colors.length];
    dot.style.setProperty("--tx", `${Math.cos(angle) * dist}px`);
    dot.style.setProperty("--ty", `${Math.sin(angle) * dist - 20}px`);
    document.body.appendChild(dot);
    setTimeout(() => dot.remove(), 750);
  }
});

// Per-user Theme Switcher (saved in localStorage)
const themeSwitcher = document.getElementById("themeSwitcher");
const savedTheme = localStorage.getItem("herbaglow_theme") || "emerald";
document.body.setAttribute("data-theme", savedTheme);
if (themeSwitcher) {
  themeSwitcher.value = savedTheme;
  themeSwitcher.addEventListener("change", (e) => {
    const t = e.target.value;
    document.body.setAttribute("data-theme", t);
    localStorage.setItem("herbaglow_theme", t);
  });
}

// Init
if (window.AOS) {
  window.AOS.init({ duration: 700, once: true });
}
fetch("/api/auth/me")
  .then((r) => r.json())
  .then((d) => { state.user = d.user || null; })
  .catch(() => {});
loadProducts();
renderCart();
