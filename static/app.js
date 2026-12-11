/* TrueChoice India Storefront + TrueChoice Minutes (10-Min Delivery) Client */

const state = {
  online: false,
  users: [],
  categories: [],
  products: [],
  coupons: [],
  wishlistIds: new Set(),
  addresses: [],
  cartItems: [],
  orders: [],
  activeUserId: null,
  selectedCategory: "all",
  selectedMinutesCategory: "all",
  offersOnly: false,
  searchQuery: "",
  minutesSearchQuery: "",
  sortBy: "featured",
  page: 1,
  pageSize: 24,
  activeAngles: {},
  modalProductId: null,
  modalAngleIndex: 0,
  appliedCoupon: null,
  cartMode: "marketplace", // 'marketplace' | 'minutes'
};

const inrFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const demoStore = {
  nextUserId: 4,
  nextAddressId: 2,
  nextOrderId: 2,
  nextPaymentId: 2,
  users: [
    { id: 1, name: "Alice Johnson", email: "alice@example.com", role: "customer" },
    { id: 2, name: "Bob Smith", email: "bob@example.com", role: "customer" },
    { id: 3, name: "Admin User", email: "admin@truechoice.local", role: "admin" },
  ],
  categories: [
    ...(window.TRUECHOICE_DEMO_CATEGORIES || []).map((c) => ({ ...c, store_section: "marketplace" })),
    ...(window.TRUECHOICE_MINUTES_CATEGORIES || []),
  ],
  products: [
    ...(window.TRUECHOICE_DEMO_PRODUCTS || []).map((p) => ({ ...p, store_section: "marketplace" })),
    ...(window.TRUECHOICE_MINUTES_PRODUCTS || []),
  ],
  coupons: window.TRUECHOICE_DEMO_COUPONS || [],
  wishlists: {},
  addresses: [
    {
      id: 1,
      user_id: 1,
      label: "Home",
      street: "12 MG Road, Indiranagar",
      city: "Bengaluru",
      state: "Karnataka",
      postal_code: "560038",
      country: "India",
      is_default: true,
    },
  ],
  carts: {},
  orders: [],
};

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function money(amount) {
  return inrFormatter.format(Number(amount || 0));
}

function getSectionCartItems(mode) {
  return state.cartItems.filter((item) => (item.store_section || "marketplace") === mode);
}

function computeTotals(items, mode) {
  const subtotal = items.reduce((sum, item) => sum + Number(item.unit_price) * item.quantity, 0);
  const afterAuto = subtotal > 5000 ? Math.round(subtotal * 0.9 * 100) / 100 : Math.round(subtotal * 100) / 100;
  const autoDiscount = Math.round((subtotal - afterAuto) * 100) / 100;

  let couponDiscount = 0;
  if (state.appliedCoupon && subtotal >= state.appliedCoupon.min_order_amount) {
    const raw = Math.round(afterAuto * (state.appliedCoupon.discount_percent / 100) * 100) / 100;
    couponDiscount =
      state.appliedCoupon.max_discount > 0
        ? Math.min(raw, state.appliedCoupon.max_discount)
        : raw;
  }

  let deliveryFee = 0;
  if (items.length > 0) {
    if (mode === "minutes") {
      deliveryFee = subtotal >= 199 ? 0 : 25;
    } else {
      deliveryFee = subtotal >= 499 ? 0 : 49;
    }
  }

  const total = Math.max(0, Math.round((subtotal - autoDiscount - couponDiscount + deliveryFee) * 100) / 100);
  return { subtotal, autoDiscount, couponDiscount, deliveryFee, total };
}

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3400);
}

async function apiRequest(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error || `Request failed (${response.status})`);
  }
  return payload;
}

function updateHolidayCountdown() {
  const el = document.getElementById("holiday-countdown");
  if (!el) return;
  const now = new Date();
  const xmas = new Date(now.getFullYear(), 11, 25);
  const newYear = new Date(now.getFullYear() + 1, 0, 1);
  const daysToXmas = Math.max(0, Math.ceil((xmas - now) / (1000 * 60 * 60 * 24)));
  const daysToNY = Math.max(0, Math.ceil((newYear - now) / (1000 * 60 * 60 * 24)));
  el.textContent = `Christmas in ${daysToXmas}d • New Year ${now.getFullYear() + 1} in ${daysToNY}d`;
}

async function init() {
  bindEvents();
  updateHolidayCountdown();

  if (window.location.protocol !== "file:") {
    try {
      const [categories, products, users, coupons] = await Promise.all([
        apiRequest("/categories"),
        apiRequest("/products"),
        apiRequest("/users"),
        apiRequest("/coupons"),
      ]);
      state.online = true;
      state.categories = categories;
      state.products = products;
      state.users = users;
      state.coupons = coupons;
    } catch {
      enableOfflineMode();
    }
  } else {
    enableOfflineMode();
  }

  updateConnectionUi();

  if (state.users.length > 0) {
    state.activeUserId = state.users[0].id;
  }

  renderUsersDropdown();
  renderCouponChips();
  renderCategoryFilters();
  renderMinutesCategoryFilters();
  renderProducts();
  renderMinutesProducts();
  await loadUserContext();
}

function enableOfflineMode() {
  state.online = false;
  state.categories = demoStore.categories;
  state.products = demoStore.products;
  state.users = demoStore.users;
  state.coupons = demoStore.coupons;
}

function updateConnectionUi() {
  const badge = document.getElementById("connection-badge");
  const banner = document.getElementById("mode-banner");
  if (state.online) {
    badge.textContent = "Live: Flask + DB";
    badge.className = "status-pill online";
    banner.classList.add("hidden");
  } else {
    badge.textContent = "Offline Preview";
    badge.className = "status-pill offline";
    banner.classList.remove("hidden");
  }
}

async function loadUserContext() {
  if (!state.activeUserId) {
    state.addresses = [];
    state.cartItems = [];
    state.orders = [];
    state.wishlistIds = new Set();
    renderAllUserPanels();
    return;
  }

  if (state.online) {
    const [addresses, cart, orders, wishlist] = await Promise.all([
      apiRequest(`/users/${state.activeUserId}/addresses`),
      apiRequest(`/cart/${state.activeUserId}`),
      apiRequest(`/users/${state.activeUserId}/orders`),
      apiRequest(`/users/${state.activeUserId}/wishlist`),
    ]);
    state.addresses = addresses;
    state.cartItems = cart.items || [];
    state.orders = orders;
    state.wishlistIds = new Set(wishlist.map((w) => w.product_id));
  } else {
    state.addresses = demoStore.addresses.filter((a) => a.user_id === state.activeUserId);
    const rawCart = demoStore.carts[state.activeUserId] || [];
    state.cartItems = rawCart.map((ci) => {
      const prod = demoStore.products.find((p) => p.id === ci.product_id);
      return {
        product_id: ci.product_id,
        product_name: prod ? prod.name : "Unknown",
        unit_price: prod ? prod.price : 0,
        unit_label: prod ? prod.unit_label : null,
        store_section: prod ? prod.store_section || "marketplace" : "marketplace",
        stock: prod ? prod.stock : 0,
        quantity: ci.quantity,
      };
    });
    state.orders = demoStore.orders.filter((o) => o.user_id === state.activeUserId);
    state.wishlistIds = new Set(demoStore.wishlists[state.activeUserId] || []);
  }

  renderAllUserPanels();
}

function renderAllUserPanels() {
  renderStats();
  renderProducts();
  renderMinutesProducts();
  renderWishlist();
  renderCart();
  renderAddresses();
  renderOrders();
}

function renderStats() {
  const mktProds = state.products.filter((p) => (p.store_section || "marketplace") === "marketplace");
  const minProds = state.products.filter((p) => p.store_section === "minutes");
  const minCartQty = getSectionCartItems("minutes").reduce((s, i) => s + i.quantity, 0);

  document.getElementById("stat-products").textContent = String(mktProds.length);
  document.getElementById("stat-offers").textContent = String(
    mktProds.filter((p) => Boolean(p.offer_label)).length
  );
  document.getElementById("stat-wishlist").textContent = String(state.wishlistIds.size);
  document.getElementById("wishlist-count").textContent = String(state.wishlistIds.size);
  document.getElementById("stat-orders").textContent = String(state.orders.length);

  document.getElementById("stat-minutes-items").textContent = String(minProds.length);
  document.getElementById("stat-minutes-cart").textContent = String(minCartQty);
  document.getElementById("minutes-cart-badge").textContent = String(minCartQty);
}

function renderUsersDropdown() {
  const select = document.getElementById("active-user-select");
  select.innerHTML = "";
  for (const user of state.users) {
    const opt = document.createElement("option");
    opt.value = String(user.id);
    opt.textContent = `${user.name} (${user.role})`;
    if (user.id === state.activeUserId) opt.selected = true;
    select.appendChild(opt);
  }
}

function renderCouponChips() {
  const container = document.getElementById("coupon-chips");
  container.innerHTML = state.coupons
    .map(
      (c) =>
        `<button type="button" class="coupon-chip" data-coupon="${escapeHtml(c.code)}">${escapeHtml(
          c.code
        )} (${c.discount_percent}% OFF &ge; ${money(c.min_order_amount)})</button>`
    )
    .join("");
}

function renderCategoryFilters() {
  const container = document.getElementById("category-filters");
  const mktCats = state.categories.filter((c) => (c.store_section || "marketplace") === "marketplace");
  const mktProds = state.products.filter((p) => (p.store_section || "marketplace") === "marketplace");

  const buttons = [
    { slug: "all", name: `All (${mktProds.length})` },
    ...mktCats.map((c) => {
      const count = mktProds.filter((p) => p.category_slug === c.slug).length;
      return { slug: c.slug, name: `${c.name} (${count})` };
    }),
  ];
  container.innerHTML = buttons
    .map(
      (cat) => `
      <button
        type="button"
        class="pill-btn ${state.selectedCategory === cat.slug ? "active" : ""}"
        data-category="${escapeHtml(cat.slug)}"
      >${escapeHtml(cat.name)}</button>
    `
    )
    .join("");
}

function renderMinutesCategoryFilters() {
  const container = document.getElementById("minutes-category-filters");
  const minCats = state.categories.filter((c) => c.store_section === "minutes");
  const minProds = state.products.filter((p) => p.store_section === "minutes");

  const buttons = [
    { slug: "all", name: `All Essentials (${minProds.length})` },
    ...minCats.map((c) => {
      const count = minProds.filter((p) => p.category_slug === c.slug).length;
      return { slug: c.slug, name: `${c.name} (${count})` };
    }),
  ];
  container.innerHTML = buttons
    .map(
      (cat) => `
      <button
        type="button"
        class="pill-btn ${state.selectedMinutesCategory === cat.slug ? "active" : ""}"
        data-minutes-category="${escapeHtml(cat.slug)}"
      >${escapeHtml(cat.name)}</button>
    `
    )
    .join("");
}

function getFilteredProducts() {
  const query = state.searchQuery.trim().toLowerCase();
  const filtered = state.products.filter((p) => {
    if ((p.store_section || "marketplace") !== "marketplace") return false;
    const catMatch =
      state.selectedCategory === "all" || p.category_slug === state.selectedCategory;
    const offerMatch = !state.offersOnly || Boolean(p.offer_label);
    const textMatch =
      !query ||
      p.name.toLowerCase().includes(query) ||
      p.sku.toLowerCase().includes(query) ||
      (p.offer_label || "").toLowerCase().includes(query) ||
      (p.category_name || "").toLowerCase().includes(query);
    return catMatch && offerMatch && textMatch;
  });

  if (state.sortBy === "price-asc") {
    filtered.sort((a, b) => a.price - b.price);
  } else if (state.sortBy === "price-desc") {
    filtered.sort((a, b) => b.price - a.price);
  } else if (state.sortBy === "rating-desc") {
    filtered.sort((a, b) => (b.avg_rating || 0) - (a.avg_rating || 0));
  } else if (state.sortBy === "discount-desc") {
    filtered.sort((a, b) => (b.discount_percent || 0) - (a.discount_percent || 0));
  } else if (state.sortBy === "name-asc") {
    filtered.sort((a, b) => a.name.localeCompare(b.name));
  }
  return filtered;
}

function renderPaginationControls(totalItems, totalPages) {
  const top = document.getElementById("pagination-controls");
  const bottom = document.getElementById("pagination-bottom");
  if (totalItems === 0) {
    top.innerHTML = "";
    bottom.innerHTML = "";
    return;
  }

  const perPageOptions = [24, 48, 120]
    .map(
      (size) =>
        `<option value="${size}" ${state.pageSize === size ? "selected" : ""}>${
          size === 120 ? "Show All" : `${size} / page`
        }</option>`
    )
    .join("");

  const pagerHtml = `
    <button type="button" class="btn btn-dark-ghost btn-sm page-prev-btn" ${
      state.page <= 1 ? "disabled" : ""
    }>&larr; Prev</button>
    <span>Page ${state.page} of ${totalPages}</span>
    <button type="button" class="btn btn-dark-ghost btn-sm page-next-btn" ${
      state.page >= totalPages ? "disabled" : ""
    }>Next &rarr;</button>
  `;

  top.innerHTML = `
    <select class="page-size-select" aria-label="Items per page">${perPageOptions}</select>
    ${pagerHtml}
  `;
  bottom.innerHTML = totalPages > 1 ? pagerHtml : "";
}

function buildProductCardHtml(p) {
  const images = p.images && p.images.length ? p.images : [];
  const activeIdx = Math.min(state.activeAngles[p.id] || 0, Math.max(0, images.length - 1));
  const activeImg = images[activeIdx];
  const wished = state.wishlistIds.has(p.id);
  const isMinutes = p.store_section === "minutes";

  let stockClass = "stock-ok";
  let stockLabel = `${p.stock} in stock`;
  if (p.stock === 0) {
    stockClass = "stock-out";
    stockLabel = "Out of stock";
  } else if (p.stock <= 10) {
    stockClass = "stock-low";
    stockLabel = `Only ${p.stock} left`;
  }

  const thumbsHtml =
    images.length > 1
      ? images
          .map(
            (img, idx) => `
          <button
            type="button"
            class="thumb-btn ${idx === activeIdx ? "active" : ""}"
            data-product-id="${p.id}"
            data-angle-index="${idx}"
            title="${escapeHtml(img.angle_label)}"
          >
            <img src="${escapeHtml(img.image_url)}" alt="${escapeHtml(p.name)} - ${escapeHtml(img.angle_label)}" loading="lazy" />
          </button>
        `
          )
          .join("")
      : "";

  const ratingHtml = p.review_count > 0
    ? `<span class="rating-pill">${p.avg_rating} &#9733; (${p.review_count})</span>`
    : "";

  const mrpHtml = p.discount_percent > 0
    ? `<div class="mrp-row"><span class="mrp-strike">${money(p.mrp)}</span><span class="off-badge">${p.discount_percent}% OFF</span></div>`
    : "";

  const offerRibbon = p.offer_label
    ? `<span class="festive-ribbon">${escapeHtml(p.offer_label)}</span>`
    : "";

  const cartEntry = state.cartItems.find((ci) => ci.product_id === p.id);
  const actionHtml = isMinutes
    ? cartEntry
      ? `<div class="minutes-stepper">
           <button type="button" class="min-dec-btn" data-product-id="${p.id}" aria-label="Decrease quantity">&minus;</button>
           <span>${cartEntry.quantity} in cart</span>
           <button type="button" class="min-inc-btn" data-product-id="${p.id}" aria-label="Increase quantity">+</button>
         </div>`
      : `<button type="button" class="btn btn-minutes btn-block add-minutes-btn" data-product-id="${p.id}" ${
          p.stock === 0 ? "disabled" : ""
        }>+ ADD (10 min)</button>`
    : `<input
         type="number"
         class="qty-input"
         min="1"
         max="${Math.max(1, p.stock)}"
         value="1"
         id="qty-${p.id}"
         aria-label="Quantity for ${escapeHtml(p.name)}"
         ${p.stock === 0 ? "disabled" : ""}
       />
       <button
         type="button"
         class="btn btn-primary btn-block add-cart-btn"
         data-product-id="${p.id}"
         ${p.stock === 0 ? "disabled" : ""}
       >
         ${p.stock === 0 ? "Unavailable" : "Add to Cart"}
       </button>`;

  return `
  <article class="product-card" data-product-card="${p.id}">
    <div class="product-gallery">
      <div class="gallery-stage" data-quick-view="${p.id}" title="Click to inspect details & reviews">
        ${
          activeImg
            ? `<img src="${escapeHtml(activeImg.image_url)}" alt="${escapeHtml(p.name)} - ${escapeHtml(activeImg.angle_label)}" loading="lazy" />`
            : ""
        }
        ${offerRibbon}
        <button
          type="button"
          class="wish-float-btn ${wished ? "active" : ""}"
          data-wishlist-toggle="${p.id}"
          title="${wished ? "Remove from wishlist" : "Save to wishlist"}"
        >${wished ? "&#9829;" : "&#9825;"}</button>
        ${
          isMinutes
            ? `<span class="eta-badge">&#9889; 10 mins</span>`
            : `<span class="angle-pill">${escapeHtml(activeImg ? activeImg.angle_label : "No Image")}</span>`
        }
        ${
          images.length > 1
            ? `<button type="button" class="angle-nav-btn angle-prev" data-step="-1" data-product-id="${p.id}" aria-label="Previous angle">&lsaquo;</button>
               <button type="button" class="angle-nav-btn angle-next" data-step="1" data-product-id="${p.id}" aria-label="Next angle">&rsaquo;</button>`
            : ""
        }
      </div>
      ${thumbsHtml ? `<div class="thumb-strip">${thumbsHtml}</div>` : ""}
    </div>

    <div>
      <div class="product-meta">
        <span class="category-tag">${escapeHtml(p.category_name || "General")}</span>
        ${p.unit_label ? `<span class="unit-pill">${escapeHtml(p.unit_label)}</span>` : ratingHtml}
      </div>
      <h3 class="product-title">${escapeHtml(p.name)}</h3>
      <div class="price-row">
        <div class="price-block">
          <span class="price">${money(p.price)}</span>
          ${mrpHtml}
        </div>
        <span class="stock-badge ${stockClass}">${escapeHtml(stockLabel)}</span>
      </div>
    </div>

    <div class="product-actions">
      ${actionHtml}
    </div>
  </article>
  `;
}

function renderProducts() {
  const grid = document.getElementById("product-grid");
  const filtered = getFilteredProducts();
  const totalItems = filtered.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / state.pageSize));
  if (state.page > totalPages) state.page = totalPages;

  const startIdx = (state.page - 1) * state.pageSize;
  const pageItems = filtered.slice(startIdx, startIdx + state.pageSize);

  const countLabel = document.getElementById("catalog-count-label");
  countLabel.textContent =
    totalItems === 0
      ? "0 matching products"
      : `Showing ${startIdx + 1}–${startIdx + pageItems.length} of ${totalItems} products`;

  renderPaginationControls(totalItems, totalPages);

  if (pageItems.length === 0) {
    grid.innerHTML = `<div class="empty-state">No products match your filter.</div>`;
    return;
  }

  grid.innerHTML = pageItems.map(buildProductCardHtml).join("");
}

function renderMinutesProducts() {
  const grid = document.getElementById("minutes-grid");
  const query = state.minutesSearchQuery.trim().toLowerCase();
  const items = state.products.filter((p) => {
    if (p.store_section !== "minutes") return false;
    const catMatch =
      state.selectedMinutesCategory === "all" || p.category_slug === state.selectedMinutesCategory;
    const textMatch =
      !query ||
      p.name.toLowerCase().includes(query) ||
      (p.category_name || "").toLowerCase().includes(query) ||
      (p.unit_label || "").toLowerCase().includes(query);
    return catMatch && textMatch;
  });

  if (items.length === 0) {
    grid.innerHTML = `<div class="empty-state">No Minutes items match your search.</div>`;
    return;
  }

  grid.innerHTML = items.map(buildProductCardHtml).join("");
}

function renderWishlist() {
  const grid = document.getElementById("wishlist-grid");
  const wishedProducts = state.products.filter((p) => state.wishlistIds.has(p.id));
  if (wishedProducts.length === 0) {
    grid.innerHTML = `<div class="empty-state">Your wishlist is empty. Tap &#9825; on any product to save it here.</div>`;
    return;
  }
  grid.innerHTML = wishedProducts.map(buildProductCardHtml).join("");
}

function setCardAngle(productId, nextIndex) {
  const product = state.products.find((p) => p.id === productId);
  if (!product || !product.images || product.images.length === 0) return;
  const len = product.images.length;
  state.activeAngles[productId] = ((nextIndex % len) + len) % len;
  renderProducts();
  renderMinutesProducts();
  renderWishlist();
}

async function openProductModal(productId) {
  state.modalProductId = productId;
  state.modalAngleIndex = state.activeAngles[productId] || 0;
  if (state.online) {
    try {
      const detailed = await apiRequest(`/products/${productId}`);
      const idx = state.products.findIndex((p) => p.id === productId);
      if (idx !== -1) state.products[idx] = detailed;
    } catch {
      // keep cached item
    }
  }
  renderProductModal();
  document.getElementById("product-modal").classList.remove("hidden");
}

function renderProductModal() {
  const product = state.products.find((p) => p.id === state.modalProductId);
  if (!product) return;
  const images = product.images || [];
  const activeImg = images[state.modalAngleIndex] || images[0];

  document.getElementById("pm-category").textContent = product.category_name || "Product";
  document.getElementById("pm-title").textContent = product.name;
  document.getElementById("pm-sku").textContent = product.unit_label
    ? `Pack: ${product.unit_label} • SKU: ${product.sku}`
    : `SKU: ${product.sku}`;

  const offerPill = document.getElementById("pm-offer-pill");
  if (product.offer_label) {
    offerPill.textContent = product.offer_label;
    offerPill.classList.remove("hidden");
  } else {
    offerPill.classList.add("hidden");
  }

  document.getElementById("pm-rating-pill").innerHTML = `${product.avg_rating || 0} &#9733; (${product.review_count || 0})`;
  document.getElementById("pm-price").textContent = money(product.price);
  document.getElementById("pm-mrp").textContent = product.discount_percent > 0 ? money(product.mrp) : "";
  document.getElementById("pm-off").textContent = product.discount_percent > 0 ? `${product.discount_percent}% OFF` : "";

  const deliveryEl = document.getElementById("pm-delivery-callout");
  deliveryEl.innerHTML =
    product.store_section === "minutes"
      ? `&#9889; Express delivery in <strong>10 minutes</strong> &bull; Free delivery on Minutes orders &#8805; &#8377;199`
      : `Estimated delivery in <strong>2&ndash;4 days</strong> &bull; Free delivery on orders &#8805; &#8377;499`;

  const stockEl = document.getElementById("pm-stock");
  if (product.stock === 0) {
    stockEl.className = "stock-badge stock-out";
    stockEl.textContent = "Out of stock";
  } else if (product.stock <= 10) {
    stockEl.className = "stock-badge stock-low";
    stockEl.textContent = `Only ${product.stock} left in stock`;
  } else {
    stockEl.className = "stock-badge stock-ok";
    stockEl.textContent = `${product.stock} in stock`;
  }

  document.getElementById("pm-qty").value = "1";
  document.getElementById("pm-qty").max = String(Math.max(1, product.stock));
  document.getElementById("pm-add-btn").disabled = product.stock === 0;

  const wishBtn = document.getElementById("pm-wish-btn");
  const wished = state.wishlistIds.has(product.id);
  wishBtn.innerHTML = wished ? "&#9829;" : "&#9825;";
  wishBtn.style.color = wished ? "#e11d48" : "";

  if (activeImg) {
    document.getElementById("pm-main-img").src = activeImg.image_url;
    document.getElementById("pm-main-img").alt = `${product.name} - ${activeImg.angle_label}`;
    document.getElementById("pm-angle-badge").textContent = activeImg.angle_label;
  }

  document.getElementById("pm-thumbs").innerHTML = images
    .map(
      (img, idx) => `
      <button type="button" class="pm-thumb-card ${idx === state.modalAngleIndex ? "active" : ""}" data-pm-angle="${idx}">
        <img src="${escapeHtml(img.image_url)}" alt="${escapeHtml(img.angle_label)}" />
        <span>${escapeHtml(img.angle_label)}</span>
      </button>
    `
    )
    .join("");

  const reviews = product.reviews || [];
  const revList = document.getElementById("pm-reviews-list");
  if (reviews.length === 0) {
    revList.innerHTML = `<div class="muted">No reviews yet. Be the first to review!</div>`;
  } else {
    revList.innerHTML = reviews
      .map(
        (r) => `
      <div class="review-item">
        <div class="review-head">
          <strong>${escapeHtml(r.title)}</strong>
          <span class="rating-pill">${r.rating} &#9733;</span>
        </div>
        <div>${escapeHtml(r.comment || "")}</div>
        <div class="muted">${escapeHtml(r.user_name || "Customer")}</div>
      </div>
    `
      )
      .join("");
  }
}

function renderCart() {
  const totalQty = state.cartItems.reduce((sum, item) => sum + item.quantity, 0);
  document.getElementById("cart-count").textContent = String(totalQty);

  const mktItems = getSectionCartItems("marketplace");
  const minItems = getSectionCartItems("minutes");
  document.getElementById("cart-mkt-count").textContent = String(
    mktItems.reduce((s, i) => s + i.quantity, 0)
  );
  document.getElementById("cart-min-count").textContent = String(
    minItems.reduce((s, i) => s + i.quantity, 0)
  );

  document.querySelectorAll(".cart-mode-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.cartMode === state.cartMode);
  });

  const activeItems = state.cartMode === "minutes" ? minItems : mktItems;
  const container = document.getElementById("cart-items-container");
  if (activeItems.length === 0) {
    container.innerHTML = `<div class="empty-state">Your ${
      state.cartMode === "minutes" ? "Minutes (10-min)" : "Storefront"
    } cart is empty.</div>`;
  } else {
    container.innerHTML = activeItems
      .map(
        (item) => `
      <div class="cart-item-row">
        <div>
          <strong>${escapeHtml(item.product_name)}</strong>
          <div class="muted">${item.unit_label ? `${escapeHtml(item.unit_label)} &bull; ` : ""}${money(
            item.unit_price
          )} &times; ${item.quantity}</div>
        </div>
        <div class="cart-item-controls">
          <button type="button" class="btn btn-ghost btn-sm cart-dec-btn" data-product-id="${item.product_id}">-1</button>
          <button type="button" class="btn btn-ghost btn-sm cart-inc-btn" data-product-id="${item.product_id}">+1</button>
          <button type="button" class="btn btn-danger btn-sm cart-rem-btn" data-product-id="${item.product_id}">Remove</button>
        </div>
      </div>
    `
      )
      .join("");
  }

  const { subtotal, autoDiscount, couponDiscount, deliveryFee, total } = computeTotals(
    activeItems,
    state.cartMode
  );
  document.getElementById("summary-subtotal").textContent = money(subtotal);
  document.getElementById("summary-auto-discount").textContent = `-${money(autoDiscount)}`;
  document.getElementById("summary-coupon-label").textContent = state.appliedCoupon
    ? `(${state.appliedCoupon.code})`
    : "";
  document.getElementById("summary-coupon-discount").textContent = `-${money(couponDiscount)}`;
  document.getElementById("summary-delivery-label").textContent =
    state.cartMode === "minutes"
      ? "10-Min Express Fee (Free ≥ ₹199)"
      : "Delivery Fee (Free ≥ ₹499)";
  document.getElementById("summary-delivery").textContent =
    activeItems.length === 0 ? money(0) : deliveryFee === 0 ? "FREE" : money(deliveryFee);
  document.getElementById("summary-total").textContent = money(total);
  document.getElementById("checkout-submit-btn").textContent =
    state.cartMode === "minutes" ? "Place 10-Min Express Order" : "Place Order";
  document.getElementById("checkout-submit-btn").disabled = activeItems.length === 0;
}

function renderAddresses() {
  const select = document.getElementById("checkout-address");
  if (state.addresses.length === 0) {
    select.innerHTML = `<option value="">No saved address (optional)</option>`;
    return;
  }
  select.innerHTML = state.addresses
    .map(
      (a) =>
        `<option value="${a.id}">${escapeHtml(a.label || "Address")}: ${escapeHtml(a.street)}, ${escapeHtml(a.city)}</option>`
    )
    .join("");
}

function buildTrackerHtml(status) {
  if (status === "cancelled") {
    return `<div class="order-tracker"><div class="track-step cancelled">Order Cancelled &bull; Stock Restored</div></div>`;
  }
  const stageIdx = { pending: 0, paid: 1, shipped: 2, delivered: 3 }[status] ?? 0;
  const labels = ["1. Ordered", "2. Confirmed", "3. Shipped", "4. Delivered"];
  return `<div class="order-tracker">${labels
    .map((lbl, idx) => `<div class="track-step ${idx <= stageIdx ? "done" : ""}">${lbl}</div>`)
    .join("")}</div>`;
}

function renderOrders() {
  const container = document.getElementById("orders-list");
  if (state.orders.length === 0) {
    container.innerHTML = `<div class="empty-state">No orders placed by this user yet.</div>`;
    return;
  }

  container.innerHTML = state.orders
    .map((order) => {
      const itemsRows = (order.items || [])
        .map(
          (item) => `
        <tr>
          <td>${escapeHtml(item.product_name || `Product #${item.product_id}`)}</td>
          <td>${item.quantity}</td>
          <td>${money(item.unit_price)}</td>
          <td>${money(item.quantity * item.unit_price)}</td>
        </tr>
      `
        )
        .join("");

      const paymentText = order.payment
        ? `${escapeHtml(order.payment.payment_method || "UPI")} &bull; ${escapeHtml(order.payment.status)} (${escapeHtml(order.payment.provider_ref || "N/A")})`
        : "Payment: Pending";

      const discountNote = order.discount_amount > 0
        ? ` &bull; Saved ${money(order.discount_amount)}${order.coupon_code ? ` (${escapeHtml(order.coupon_code)})` : ""}`
        : "";

      const etaBadge =
        order.order_type === "minutes"
          ? `<span class="order-eta-pill">&#9889; ${escapeHtml(order.delivery_eta_text || "Arriving in 10 mins")}</span>`
          : `<span class="sku-tag">${escapeHtml(order.delivery_eta_text || "2-4 days")}</span>`;

      return `
      <article class="order-card">
        <div class="order-header">
          <div>
            <strong>Order #${order.id}</strong>
            <span class="sku-tag"> &bull; ${new Date(order.placed_at).toLocaleString()}</span>
            ${etaBadge}
          </div>
          <span class="category-tag">${escapeHtml(order.status.toUpperCase())}</span>
        </div>

        ${buildTrackerHtml(order.status)}

        <table class="order-items-table">
          <thead>
            <tr>
              <th>Product</th>
              <th>Qty</th>
              <th>Unit Price</th>
              <th>Line Total</th>
            </tr>
          </thead>
          <tbody>${itemsRows}</tbody>
        </table>

        <div class="order-footer">
          <span class="muted">${paymentText}${discountNote}</span>
          <div>
            <strong>Total: ${money(order.total)}</strong>
            ${
              order.status !== "cancelled"
                ? `<button type="button" class="btn btn-ghost btn-sm cancel-order-btn" data-order-id="${order.id}">Cancel Order</button>`
                : ""
            }
            <button type="button" class="btn btn-danger btn-sm delete-order-btn" data-order-id="${order.id}">
              Delete
            </button>
          </div>
        </div>
      </article>
    `;
    })
    .join("");
}

async function toggleWishlist(productId) {
  if (!state.activeUserId) {
    showToast("Select a user first", "error");
    return;
  }
  const exists = state.wishlistIds.has(productId);
  try {
    if (state.online) {
      if (exists) {
        await apiRequest(`/users/${state.activeUserId}/wishlist/${productId}`, { method: "DELETE" });
      } else {
        await apiRequest(`/users/${state.activeUserId}/wishlist`, {
          method: "POST",
          body: JSON.stringify({ product_id: productId }),
        });
      }
    } else {
      const arr = demoStore.wishlists[state.activeUserId] || [];
      demoStore.wishlists[state.activeUserId] = exists
        ? arr.filter((id) => id !== productId)
        : [...arr, productId];
    }
    await loadUserContext();
    if (state.modalProductId === productId) renderProductModal();
    showToast(exists ? "Removed from wishlist" : "Saved to wishlist", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function addToCart(productId, quantity, silent = false) {
  if (!state.activeUserId) {
    showToast("Select or create a user first", "error");
    return;
  }

  try {
    if (state.online) {
      await apiRequest("/cart", {
        method: "POST",
        body: JSON.stringify({
          user_id: state.activeUserId,
          product_id: productId,
          quantity,
        }),
      });
    } else {
      const cart = demoStore.carts[state.activeUserId] || [];
      const existing = cart.find((i) => i.product_id === productId);
      if (existing) existing.quantity += quantity;
      else cart.push({ product_id: productId, quantity });
      demoStore.carts[state.activeUserId] = cart;
    }

    await loadUserContext();
    if (!silent) showToast("Added to cart", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function adjustCartQuantity(productId, delta) {
  try {
    if (state.online) {
      await apiRequest("/cart", {
        method: "PATCH",
        body: JSON.stringify({
          user_id: state.activeUserId,
          product_id: productId,
          delta,
        }),
      });
    } else {
      const cart = demoStore.carts[state.activeUserId] || [];
      const item = cart.find((i) => i.product_id === productId);
      if (item) {
        item.quantity += delta;
        if (item.quantity <= 0) {
          demoStore.carts[state.activeUserId] = cart.filter((i) => i.product_id !== productId);
        }
      }
    }
    await loadUserContext();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function removeFromCart(productId) {
  try {
    if (state.online) {
      await apiRequest(`/cart/${state.activeUserId}/items/${productId}`, {
        method: "DELETE",
      });
    } else {
      const cart = demoStore.carts[state.activeUserId] || [];
      demoStore.carts[state.activeUserId] = cart.filter((i) => i.product_id !== productId);
    }
    await loadUserContext();
  } catch (err) {
    showToast(err.message, "error");
  }
}

function applyCouponCode(rawCode) {
  const code = (rawCode || "").trim().toUpperCase();
  if (!code) {
    state.appliedCoupon = null;
    renderCart();
    return;
  }
  const found = state.coupons.find((c) => c.code === code && c.is_active);
  if (!found) {
    showToast(`Invalid coupon code: ${code}`, "error");
    return;
  }
  const activeItems = getSectionCartItems(state.cartMode);
  const subtotal = activeItems.reduce((sum, i) => sum + Number(i.unit_price) * i.quantity, 0);
  if (subtotal < found.min_order_amount) {
    showToast(`${code} requires minimum subtotal of ${money(found.min_order_amount)}`, "error");
    return;
  }
  state.appliedCoupon = found;
  document.getElementById("coupon-input").value = found.code;
  renderCart();
  showToast(`Applied coupon ${found.code}`, "success");
}

async function handleCheckout(event) {
  event.preventDefault();
  const activeItems = getSectionCartItems(state.cartMode);
  if (activeItems.length === 0) return;

  const addressIdRaw = document.getElementById("checkout-address").value;
  const addressId = addressIdRaw ? Number(addressIdRaw) : null;
  const paymentMethod = document.getElementById("payment-method-select").value;
  const paymentRef =
    paymentMethod === "COD"
      ? null
      : document.getElementById("payment-ref-input").value.trim() || `${paymentMethod}-TXN-1001`;
  const couponCode = state.appliedCoupon ? state.appliedCoupon.code : null;
  const items = activeItems.map((i) => ({
    product_id: i.product_id,
    quantity: i.quantity,
  }));

  try {
    let createdOrder;
    if (state.online) {
      createdOrder = await apiRequest("/orders", {
        method: "POST",
        body: JSON.stringify({
          user_id: state.activeUserId,
          address_id: addressId,
          order_type: state.cartMode,
          items,
          payment_method: paymentMethod,
          payment_ref: paymentRef,
          coupon_code: couponCode,
          clear_cart: true,
        }),
      });
      state.products = await apiRequest("/products");
    } else {
      for (const reqItem of items) {
        const prod = demoStore.products.find((p) => p.id === reqItem.product_id);
        if (!prod || prod.stock < reqItem.quantity) {
          throw new Error(`Insufficient stock for product ${reqItem.product_id}`);
        }
      }
      const orderId = demoStore.nextOrderId++;
      const orderItems = items.map((reqItem) => {
        const prod = demoStore.products.find((p) => p.id === reqItem.product_id);
        prod.stock -= reqItem.quantity;
        return {
          order_id: orderId,
          product_id: prod.id,
          product_name: prod.name,
          quantity: reqItem.quantity,
          unit_price: prod.price,
        };
      });
      const { autoDiscount, couponDiscount, deliveryFee, total } = computeTotals(orderItems, state.cartMode);
      createdOrder = {
        id: orderId,
        user_id: state.activeUserId,
        address_id: addressId,
        order_type: state.cartMode,
        delivery_eta_text: state.cartMode === "minutes" ? "Arriving in 10 mins" : "2-4 days",
        coupon_code: couponCode,
        discount_amount: autoDiscount + couponDiscount,
        delivery_fee: deliveryFee,
        total,
        placed_at: new Date().toISOString(),
        status: paymentMethod === "COD" ? "pending" : "paid",
        items: orderItems,
        payment: {
          id: demoStore.nextPaymentId++,
          order_id: orderId,
          amount: total,
          payment_method: paymentMethod,
          status: paymentMethod === "COD" ? "pending" : "completed",
          provider_ref: paymentRef || "COD-PAY-ON-DELIVERY",
        },
      };
      demoStore.orders.unshift(createdOrder);
      const checkedPids = new Set(items.map((i) => i.product_id));
      demoStore.carts[state.activeUserId] = (demoStore.carts[state.activeUserId] || []).filter(
        (ci) => !checkedPids.has(ci.product_id)
      );
      state.products = demoStore.products;
    }

    state.appliedCoupon = null;
    document.getElementById("coupon-input").value = "";
    await loadUserContext();
    closeDrawer();
    showToast(
      `Order #${createdOrder.id} placed (${money(createdOrder.total)}) • ${createdOrder.delivery_eta_text}`,
      "success"
    );
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleSaveAddress() {
  const payload = {
    label: document.getElementById("addr-label").value.trim() || "Home",
    street: document.getElementById("addr-street").value.trim(),
    city: document.getElementById("addr-city").value.trim(),
    state: document.getElementById("addr-state").value.trim(),
    postal_code: document.getElementById("addr-postal").value.trim(),
    country: document.getElementById("addr-country").value.trim(),
  };
  if (!payload.street || !payload.city || !payload.postal_code || !payload.country) {
    showToast("Street, city, PIN code, and country are required", "error");
    return;
  }

  try {
    if (state.online) {
      await apiRequest(`/users/${state.activeUserId}/addresses`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } else {
      demoStore.addresses.push({
        id: demoStore.nextAddressId++,
        user_id: state.activeUserId,
        ...payload,
        is_default: false,
      });
    }
    document.getElementById("new-address-box").classList.add("hidden");
    await loadUserContext();
    showToast("Address saved", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleReviewSubmit(event) {
  event.preventDefault();
  if (!state.modalProductId || !state.activeUserId) return;
  const rating = Number(document.getElementById("rev-rating").value);
  const title = document.getElementById("rev-title").value.trim();
  const comment = document.getElementById("rev-comment").value.trim();

  try {
    if (state.online) {
      await apiRequest(`/products/${state.modalProductId}/reviews`, {
        method: "POST",
        body: JSON.stringify({
          user_id: state.activeUserId,
          rating,
          title,
          comment,
        }),
      });
      state.products = await apiRequest("/products");
      await openProductModal(state.modalProductId);
    } else {
      const prod = demoStore.products.find((p) => p.id === state.modalProductId);
      const user = state.users.find((u) => u.id === state.activeUserId);
      prod.reviews = prod.reviews || [];
      prod.reviews.unshift({
        user_name: user ? user.name : "Customer",
        rating,
        title,
        comment,
      });
      prod.review_count = prod.reviews.length;
      prod.avg_rating =
        Math.round((prod.reviews.reduce((s, r) => s + r.rating, 0) / prod.review_count) * 10) / 10;
      renderProductModal();
    }
    renderProducts();
    renderMinutesProducts();
    document.getElementById("review-form").reset();
    showToast("Review submitted", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleRegisterUser(event) {
  event.preventDefault();
  const payload = {
    name: document.getElementById("reg-name").value.trim(),
    email: document.getElementById("reg-email").value.trim(),
    password: document.getElementById("reg-password").value,
    role: document.getElementById("reg-role").value,
  };

  try {
    let created;
    if (state.online) {
      created = await apiRequest("/users", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      state.users = await apiRequest("/users");
    } else {
      if (demoStore.users.some((u) => u.email.toLowerCase() === payload.email.toLowerCase())) {
        throw new Error("Email already registered");
      }
      created = {
        id: demoStore.nextUserId++,
        name: payload.name,
        email: payload.email.toLowerCase(),
        role: payload.role,
      };
      demoStore.users.push(created);
      state.users = demoStore.users;
    }

    state.activeUserId = created.id;
    renderUsersDropdown();
    await loadUserContext();
    document.getElementById("register-form").reset();
    document.getElementById("register-modal").classList.add("hidden");
    showToast(`Registered ${created.name}`, "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function cancelOrder(orderId) {
  try {
    if (state.online) {
      await apiRequest(`/orders/${orderId}/cancel`, { method: "POST" });
      state.products = await apiRequest("/products");
    } else {
      const ord = demoStore.orders.find((o) => o.id === orderId);
      if (ord && ord.status !== "cancelled") {
        ord.status = "cancelled";
        for (const item of ord.items) {
          const prod = demoStore.products.find((p) => p.id === item.product_id);
          if (prod) prod.stock += item.quantity;
        }
      }
    }
    await loadUserContext();
    showToast(`Order #${orderId} cancelled & stock restored`, "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function deleteOrder(orderId) {
  try {
    if (state.online) {
      await apiRequest(`/orders/${orderId}`, { method: "DELETE" });
    } else {
      demoStore.orders = demoStore.orders.filter((o) => o.id !== orderId);
    }
    await loadUserContext();
    showToast(`Order #${orderId} deleted`, "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

function openDrawer(mode = null) {
  if (mode) {
    state.cartMode = mode;
  } else if (getSectionCartItems("minutes").length > 0 && getSectionCartItems("marketplace").length === 0) {
    state.cartMode = "minutes";
  }
  renderCart();
  document.getElementById("cart-backdrop").classList.remove("hidden");
  document.getElementById("cart-drawer").classList.remove("hidden");
}

function closeDrawer() {
  document.getElementById("cart-backdrop").classList.add("hidden");
  document.getElementById("cart-drawer").classList.add("hidden");
}

function handleCatalogClick(e) {
  const wishBtn = e.target.closest("[data-wishlist-toggle]");
  if (wishBtn) {
    e.stopPropagation();
    toggleWishlist(Number(wishBtn.dataset.wishlistToggle));
    return;
  }

  const navBtn = e.target.closest(".angle-nav-btn");
  if (navBtn) {
    e.stopPropagation();
    const pid = Number(navBtn.dataset.productId);
    setCardAngle(pid, (state.activeAngles[pid] || 0) + Number(navBtn.dataset.step));
    return;
  }

  const thumbBtn = e.target.closest(".thumb-btn");
  if (thumbBtn) {
    setCardAngle(Number(thumbBtn.dataset.productId), Number(thumbBtn.dataset.angleIndex));
    return;
  }

  const stage = e.target.closest("[data-quick-view]");
  if (stage) {
    openProductModal(Number(stage.dataset.quickView));
    return;
  }

  const minAdd = e.target.closest(".add-minutes-btn");
  if (minAdd) {
    state.cartMode = "minutes";
    addToCart(Number(minAdd.dataset.productId), 1);
    return;
  }

  const minInc = e.target.closest(".min-inc-btn");
  if (minInc) {
    state.cartMode = "minutes";
    adjustCartQuantity(Number(minInc.dataset.productId), 1);
    return;
  }

  const minDec = e.target.closest(".min-dec-btn");
  if (minDec) {
    state.cartMode = "minutes";
    adjustCartQuantity(Number(minDec.dataset.productId), -1);
    return;
  }

  const btn = e.target.closest(".add-cart-btn");
  if (btn) {
    state.cartMode = "marketplace";
    const pid = Number(btn.dataset.productId);
    const qtyInput = document.getElementById(`qty-${pid}`);
    addToCart(pid, Math.max(1, Number(qtyInput ? qtyInput.value : 1)));
  }
}

function bindEvents() {
  document.querySelectorAll(".nav-tab").forEach((tabBtn) => {
    tabBtn.addEventListener("click", () => {
      document.querySelectorAll(".nav-tab").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      tabBtn.classList.add("active");
      document.getElementById(`tab-${tabBtn.dataset.tab}`).classList.add("active");
    });
  });

  document.getElementById("category-filters").addEventListener("click", (e) => {
    const btn = e.target.closest(".pill-btn");
    if (!btn) return;
    state.selectedCategory = btn.dataset.category;
    state.page = 1;
    renderCategoryFilters();
    renderProducts();
  });

  document.getElementById("minutes-category-filters").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-minutes-category]");
    if (!btn) return;
    state.selectedMinutesCategory = btn.dataset.minutesCategory;
    renderMinutesCategoryFilters();
    renderMinutesProducts();
  });

  document.getElementById("festive-only-btn").addEventListener("click", (e) => {
    state.offersOnly = !state.offersOnly;
    e.currentTarget.classList.toggle("active", state.offersOnly);
    state.page = 1;
    renderProducts();
  });

  document.getElementById("search-input").addEventListener("input", (e) => {
    state.searchQuery = e.target.value;
    state.page = 1;
    renderProducts();
  });

  document.getElementById("minutes-search-input").addEventListener("input", (e) => {
    state.minutesSearchQuery = e.target.value;
    renderMinutesProducts();
  });

  document.getElementById("sort-select").addEventListener("change", (e) => {
    state.sortBy = e.target.value;
    state.page = 1;
    renderProducts();
  });

  document.addEventListener("click", (e) => {
    if (e.target.closest(".page-prev-btn")) {
      state.page = Math.max(1, state.page - 1);
      renderProducts();
    } else if (e.target.closest(".page-next-btn")) {
      state.page += 1;
      renderProducts();
    }
  });

  document.addEventListener("change", (e) => {
    if (e.target.classList.contains("page-size-select")) {
      state.pageSize = Number(e.target.value);
      state.page = 1;
      renderProducts();
    }
  });

  document.getElementById("product-grid").addEventListener("click", handleCatalogClick);
  document.getElementById("minutes-grid").addEventListener("click", handleCatalogClick);
  document.getElementById("wishlist-grid").addEventListener("click", handleCatalogClick);

  document.getElementById("pm-thumbs").addEventListener("click", (e) => {
    const thumb = e.target.closest("[data-pm-angle]");
    if (!thumb) return;
    state.modalAngleIndex = Number(thumb.dataset.pmAngle);
    renderProductModal();
  });

  document.getElementById("pm-add-btn").addEventListener("click", () => {
    if (!state.modalProductId) return;
    const prod = state.products.find((p) => p.id === state.modalProductId);
    state.cartMode = prod && prod.store_section === "minutes" ? "minutes" : "marketplace";
    addToCart(state.modalProductId, Math.max(1, Number(document.getElementById("pm-qty").value || 1)));
  });

  document.getElementById("pm-wish-btn").addEventListener("click", () => {
    if (state.modalProductId) toggleWishlist(state.modalProductId);
  });

  document.getElementById("review-form").addEventListener("submit", handleReviewSubmit);

  document.getElementById("close-product-modal-btn").addEventListener("click", () => {
    document.getElementById("product-modal").classList.add("hidden");
  });

  document.getElementById("cart-items-container").addEventListener("click", (e) => {
    const dec = e.target.closest(".cart-dec-btn");
    if (dec) adjustCartQuantity(Number(dec.dataset.productId), -1);
    const inc = e.target.closest(".cart-inc-btn");
    if (inc) adjustCartQuantity(Number(inc.dataset.productId), 1);
    const rem = e.target.closest(".cart-rem-btn");
    if (rem) removeFromCart(Number(rem.dataset.productId));
  });

  document.querySelectorAll(".cart-mode-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      state.cartMode = tab.dataset.cartMode;
      state.appliedCoupon = null;
      document.getElementById("coupon-input").value = "";
      renderCart();
    });
  });

  document.getElementById("apply-coupon-btn").addEventListener("click", () => {
    applyCouponCode(document.getElementById("coupon-input").value);
  });

  document.getElementById("coupon-chips").addEventListener("click", (e) => {
    const chip = e.target.closest("[data-coupon]");
    if (chip) applyCouponCode(chip.dataset.coupon);
  });

  document.getElementById("payment-method-select").addEventListener("change", (e) => {
    document.getElementById("payment-ref-group").classList.toggle("hidden", e.target.value === "COD");
  });

  document.getElementById("orders-list").addEventListener("click", (e) => {
    const cancelBtn = e.target.closest(".cancel-order-btn");
    if (cancelBtn) cancelOrder(Number(cancelBtn.dataset.orderId));
    const del = e.target.closest(".delete-order-btn");
    if (del) deleteOrder(Number(del.dataset.orderId));
  });

  document.getElementById("active-user-select").addEventListener("change", async (e) => {
    state.activeUserId = Number(e.target.value);
    state.appliedCoupon = null;
    await loadUserContext();
  });

  document.getElementById("open-cart-btn").addEventListener("click", () => openDrawer());
  document.getElementById("open-minutes-cart-btn").addEventListener("click", () => openDrawer("minutes"));
  document.getElementById("close-cart-btn").addEventListener("click", closeDrawer);
  document.getElementById("cart-backdrop").addEventListener("click", closeDrawer);

  document.getElementById("toggle-address-form-btn").addEventListener("click", () => {
    document.getElementById("new-address-box").classList.toggle("hidden");
  });
  document.getElementById("save-address-btn").addEventListener("click", handleSaveAddress);
  document.getElementById("checkout-form").addEventListener("submit", handleCheckout);

  document.getElementById("open-register-btn").addEventListener("click", () => {
    document.getElementById("register-modal").classList.remove("hidden");
  });
  document.getElementById("close-register-btn").addEventListener("click", () => {
    document.getElementById("register-modal").classList.add("hidden");
  });
  document.getElementById("register-form").addEventListener("submit", handleRegisterUser);

  document.getElementById("refresh-orders-btn").addEventListener("click", loadUserContext);
}

document.addEventListener("DOMContentLoaded", init);
