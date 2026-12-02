let currentFilter = "all";

async function loadAdminOrders() {
  const res = await fetch(`/api/admin/orders?status=${encodeURIComponent(currentFilter)}`);
  const data = await res.json();

  const stats = data.stats || {};
  document.getElementById("statOrders").textContent = stats.total_orders || 0;
  document.getElementById("statOnlineRev").textContent = `$${Number(stats.online_revenue || 0).toFixed(2)}`;
  document.getElementById("statTotalRev").textContent = `$${Number(stats.total_revenue || 0).toFixed(2)}`;
  document.getElementById("statActive").textContent = stats.active_orders || 0;

  const tbody = document.getElementById("ordersTableBody");
  const orders = data.orders || [];

  if (!orders.length) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--muted);padding:32px;">No orders found.</td></tr>`;
    return;
  }

  tbody.innerHTML = orders
    .map((o) => {
      const itemsHtml = (o.items || [])
        .map((i) => `<div>${i.product_name} &times; ${i.quantity}</div>`)
        .join("");
      const payBadge =
        o.payment_status === "paid"
          ? `<span class="badge badge-paid">PAID</span>`
          : `<span class="badge badge-pending">${o.payment_status}</span>`;

      return `
        <tr>
          <td>
            <strong>${o.order_number}</strong>
            <div style="font-size:0.76rem;color:var(--muted)">${o.created_at}</div>
          </td>
          <td>
            <strong>${o.customer_name}</strong>
            <div style="font-size:0.78rem;color:var(--muted)">${o.customer_email}<br>${o.city}, ${o.postal_code}</div>
          </td>
          <td>${itemsHtml}</td>
          <td>
            ${payBadge}
            <div style="font-size:0.78rem;color:var(--muted);margin-top:4px">${o.payment_method.toUpperCase()} &bull; ${o.transaction_id || "-"}</div>
          </td>
          <td><strong>$${Number(o.total_amount).toFixed(2)}</strong></td>
          <td>
            <select class="status-select" onchange="updateOrderStatus(${o.id}, this.value)">
              ${["pending", "processing", "shipped", "delivered", "cancelled"]
                .map(
                  (st) =>
                    `<option value="${st}" ${o.order_status === st ? "selected" : ""}>${st.toUpperCase()}</option>`
                )
                .join("")}
            </select>
          </td>
        </tr>
      `;
    })
    .join("");
}

window.updateOrderStatus = async function (orderId, newStatus) {
  await fetch(`/api/admin/orders/${orderId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ order_status: newStatus }),
  });
  loadAdminOrders();
};

document.getElementById("adminStatusFilters").addEventListener("click", (e) => {
  const btn = e.target.closest(".pill");
  if (!btn) return;
  document.querySelectorAll("#adminStatusFilters .pill").forEach((p) => p.classList.remove("active"));
  btn.classList.add("active");
  currentFilter = btn.dataset.status;
  loadAdminOrders();
});

loadAdminOrders();
