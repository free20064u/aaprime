(() => {
  const toastElement = document.getElementById("appToast");
  const toastMessage = document.getElementById("toastMessage");
  const toast = toastElement && window.bootstrap
    ? new bootstrap.Toast(toastElement, { delay: 5000 })
    : null;

  document.querySelectorAll(".app-messages .alert").forEach((alert) => {
    window.setTimeout(() => {
      if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(alert).close();
      else alert.remove();
    }, 5000);
  });

  function showToast(message) {
    if (!toast || !toastMessage) return;
    toastMessage.textContent = message;
    toast.show();
  }

  document.querySelectorAll("[data-toast]").forEach((button) => {
    button.addEventListener("click", (event) => {
      if (button.tagName === "A") event.preventDefault();
      showToast(button.dataset.toast);
    });
  });

  const sidebar = document.getElementById("appSidebar");
  const scrim = document.querySelector(".sidebar-scrim");
  function closeSidebar() {
    if (!sidebar || !scrim) return;
    sidebar.classList.remove("open");
    scrim.classList.remove("visible");
  }
  document.querySelector("[data-sidebar-toggle]")?.addEventListener("click", () => {
    sidebar?.classList.add("open");
    scrim?.classList.add("visible");
  });
  scrim?.addEventListener("click", closeSidebar);
  document.querySelectorAll(".side-nav .nav-link").forEach((link) => {
    link.addEventListener("click", closeSidebar);
  });

  const search = document.getElementById("productSearch");
  const productTiles = [...document.querySelectorAll("[data-add-product]")];
  let selectedCategory = "All";
  function filterProducts() {
    const query = (search?.value || "").trim().toLowerCase();
    productTiles.forEach((tile) => {
      const matchesCategory = selectedCategory === "All" || tile.dataset.category === selectedCategory;
      const matchesQuery = tile.dataset.name.toLowerCase().includes(query);
      tile.hidden = !(matchesCategory && matchesQuery);
    });
  }
  search?.addEventListener("input", filterProducts);
  document.querySelectorAll(".category-pill[data-category]").forEach((button) => {
    button.addEventListener("click", () => {
      selectedCategory = button.dataset.category;
      document.querySelectorAll(".category-pill").forEach((pill) => pill.classList.toggle("selected", pill === button));
      filterProducts();
    });
  });

  const cart = new Map();
  const cartItems = document.getElementById("cartItems");
  const cartSubtotal = document.getElementById("cartSubtotal");
  const cartTotal = document.getElementById("cartTotal");
  const completeSaleTotal = document.getElementById("completeSaleTotal");
  const checkoutForm = document.getElementById("checkoutForm");
  const saleItemsInput = document.getElementById("id_items");
  const paymentMethodInput = document.getElementById("id_payment_method");
  const customerInput = document.getElementById("id_customer");
  const paymentOptions = [...document.querySelectorAll(".payment-option")];
  const creditPaymentOption = document.querySelector('.payment-option[data-payment-method="credit"]');
  const cashTender = document.getElementById("cashTender");
  const amountReceivedInput = document.getElementById("amountReceived");
  const cashBalanceLabel = document.getElementById("cashBalanceLabel");
  const cashBalanceAmount = document.getElementById("cashBalanceAmount");
  const formatMoney = (amount) => `GHC ${amount.toFixed(2)}`;

  function cartTotalAmount() {
    return [...cart.values()].reduce((sum, item) => sum + item.price * item.quantity, 0);
  }

  function updateCashBalance() {
    const isCashPayment = paymentMethodInput?.value === "cash";
    if (cashTender) cashTender.hidden = !isCashPayment;
    if (!isCashPayment || !cashBalanceLabel || !cashBalanceAmount) return;

    const total = cartTotalAmount();
    const received = Number(amountReceivedInput?.value);
    const validReceived = Number.isFinite(received) && received >= 0 ? received : 0;
    const difference = validReceived - total;
    const hasShortfall = difference < 0;
    cashBalanceLabel.textContent = hasShortfall ? "Balance due" : "Change due";
    cashBalanceAmount.textContent = formatMoney(Math.abs(difference));
    cashTender?.classList.toggle("has-shortfall", hasShortfall && validReceived > 0);
  }

  function selectPaymentMethod(paymentMethod) {
    paymentOptions.forEach((button) => {
      button.classList.toggle("active", button.dataset.paymentMethod === paymentMethod);
    });
    if (paymentMethodInput) paymentMethodInput.value = paymentMethod;
    updateCashBalance();
  }

  function updateCreditPaymentAvailability() {
    if (!creditPaymentOption) return;
    const hasCustomer = Boolean(customerInput?.value);
    creditPaymentOption.disabled = !hasCustomer;
    creditPaymentOption.title = hasCustomer ? "" : "Select a customer before using credit.";
    if (!hasCustomer && paymentMethodInput?.value === "credit") {
      selectPaymentMethod("cash");
    }
  }

  function renderCart() {
    if (!cartItems) return;
    cartItems.replaceChildren();
    if (cart.size === 0) {
      const empty = document.createElement("div");
      empty.className = "cart-empty";
      empty.innerHTML = '<span><i class="bi bi-basket2"></i></span><strong>Your sale is empty</strong><small>Select a drink to add it to this sale.</small>';
      cartItems.append(empty);
    } else {
      cart.forEach((item, productId) => {
        const row = document.createElement("div");
        row.className = "cart-item";
        const info = document.createElement("div");
        info.className = "cart-item-info";
        const title = document.createElement("strong");
        title.textContent = item.name;
        const price = document.createElement("small");
        price.textContent = `${formatMoney(item.price)} each`;
        info.append(title, price);

        const controls = document.createElement("div");
        controls.className = "quantity-control";
        const decrement = document.createElement("button");
        decrement.type = "button";
        decrement.setAttribute("aria-label", `Remove one ${item.name}`);
        decrement.innerHTML = '<i class="bi bi-dash"></i>';
        decrement.addEventListener("click", () => changeQuantity(productId, -1));
        const quantity = document.createElement("span");
        quantity.textContent = item.quantity;
        const increment = document.createElement("button");
        increment.type = "button";
        increment.setAttribute("aria-label", `Add one ${item.name}`);
        increment.innerHTML = '<i class="bi bi-plus"></i>';
        increment.addEventListener("click", () => changeQuantity(productId, 1));
        increment.disabled = item.quantity >= item.stock;
        controls.append(decrement, quantity, increment);
        row.append(info, controls);
        cartItems.append(row);
      });
    }

    const total = cartTotalAmount();
    if (cartSubtotal) cartSubtotal.textContent = formatMoney(total);
    if (cartTotal) cartTotal.textContent = formatMoney(total);
    if (completeSaleTotal) completeSaleTotal.textContent = formatMoney(total);
    if (saleItemsInput) {
      saleItemsInput.value = JSON.stringify([...cart.values()].map((item) => ({
        product_id: item.productId,
        quantity: item.quantity,
      })));
    }
    updateCashBalance();
  }

  function changeQuantity(productId, delta) {
    const item = cart.get(productId);
    if (!item) return;
    if (delta > 0 && item.quantity >= item.stock) {
      showToast(`Only ${item.stock} units of ${item.name} are in stock.`);
      return;
    }
    item.quantity += delta;
    if (item.quantity <= 0) cart.delete(productId);
    renderCart();
  }

  productTiles.forEach((tile) => {
    tile.addEventListener("click", () => {
      const productId = tile.dataset.productId;
      const item = cart.get(productId) || {
        productId: Number(productId),
        name: tile.dataset.name,
        price: Number(tile.dataset.price),
        stock: Number(tile.dataset.stock),
        quantity: 0,
      };
      if (item.quantity >= item.stock) {
        showToast(`Only ${item.stock} units of ${item.name} are in stock.`);
        return;
      }
      item.quantity += 1;
      cart.set(productId, item);
      renderCart();
    });
  });
  document.querySelector("[data-clear-cart]")?.addEventListener("click", () => {
    cart.clear();
    renderCart();
  });
  checkoutForm?.addEventListener("submit", (event) => {
    if (cart.size === 0) {
      event.preventDefault();
      showToast("Add at least one product before completing this sale.");
      return;
    }
    if (paymentMethodInput?.value === "cash") {
      const received = Number(amountReceivedInput?.value);
      if (!Number.isFinite(received) || received < cartTotalAmount()) {
        event.preventDefault();
        showToast("Enter the full cash amount received before completing this sale.");
        amountReceivedInput?.focus();
        return;
      }
    }
    if (saleItemsInput) {
      saleItemsInput.value = JSON.stringify([...cart.values()].map((item) => ({
        product_id: item.productId,
        quantity: item.quantity,
      })));
    }
  });
  paymentOptions.forEach((option) => {
    option.addEventListener("click", () => {
      selectPaymentMethod(option.dataset.paymentMethod);
    });
  });
  customerInput?.addEventListener("change", updateCreditPaymentAvailability);
  amountReceivedInput?.addEventListener("input", updateCashBalance);
  updateCreditPaymentAvailability();
  updateCashBalance();

  const applyDropdownFilters = (panel) => {
    const categoryFilter = panel?.querySelector("[data-inventory-category]");
    const stockFilter = panel?.querySelector("[data-inventory-stock]");
    const creditFilter = panel?.querySelector("[data-credit-status]");
    const category = categoryFilter?.value || "All Categories";
    const stock = stockFilter?.value || "All Status";
    const creditStatus = creditFilter?.value || "";
    panel?.querySelectorAll("[data-table-row]").forEach((row) => {
      const quantity = Number(row.dataset.stock);
      const matchesCategory = category === "All Categories" || row.dataset.category === category;
      const matchesStock = stock === "All Status"
        || (stock === "In stock" && quantity >= 8)
        || (stock === "Low stock" && quantity > 0 && quantity < 8)
        || (stock === "Out of stock" && quantity === 0);
      row.hidden = !(
        matchesCategory
        && matchesStock
        && (!creditStatus || row.dataset.creditStatus === creditStatus)
      );
    });
  };

  let serverSearchHandler = null;
  document.querySelectorAll(".table-panel [data-server-search]").forEach((input) => {
    const panel = input.closest(".table-panel");
    const form = input.closest("form");
    const categoryFilter = panel?.querySelector("[data-inventory-category]");
    const stockFilter = panel?.querySelector("[data-inventory-stock]");
    let debounceTimer = null;
    let activeController = null;

    const runSearch = async () => {
      if (!form || !panel) return;
      const target = new URL(form.getAttribute("action") || window.location.pathname, window.location.origin);
      const query = input.value.trim();
      if (query) target.searchParams.set(input.name || "q", query);

      activeController?.abort();
      const controller = new AbortController();
      activeController = controller;
      try {
        const response = await fetch(target, {
          headers: { "X-Requested-With": "fetch" },
          signal: controller.signal,
        });
        if (!response.ok) return;
        const html = await response.text();
        const doc = new DOMParser().parseFromString(html, "text/html");
        const nextResults = doc.querySelector("[data-search-results]");
        const currentResults = panel.querySelector("[data-search-results]");
        if (nextResults && currentResults) {
          currentResults.replaceWith(nextResults);
          applyDropdownFilters(panel);
          window.history.replaceState(null, "", target);
        }
      } catch (error) {
        if (error.name !== "AbortError") {
          form.submit();
        }
      } finally {
        if (activeController === controller) activeController = null;
      }
    };

    const scheduleSearch = () => {
      window.clearTimeout(debounceTimer);
      debounceTimer = window.setTimeout(runSearch, 250);
    };

    serverSearchHandler = (value) => {
      input.value = value;
      scheduleSearch();
    };

    input.addEventListener("input", scheduleSearch);
    form?.addEventListener("submit", (event) => {
      event.preventDefault();
      window.clearTimeout(debounceTimer);
      runSearch();
    });
    categoryFilter?.addEventListener("change", () => applyDropdownFilters(panel));
    stockFilter?.addEventListener("change", () => applyDropdownFilters(panel));
  });

  document.querySelectorAll(".table-panel [data-table-search]").forEach((input) => {
    const panel = input.closest(".table-panel");
    const rows = panel ? [...panel.querySelectorAll("[data-table-row]")] : [];
    const categoryFilter = panel?.querySelector("[data-inventory-category]");
    const stockFilter = panel?.querySelector("[data-inventory-stock]");
    const creditFilter = panel?.querySelector("[data-credit-status]");
    const filterRows = () => {
      const query = input.value.trim().toLowerCase();
      const category = categoryFilter?.value || "All Categories";
      const stock = stockFilter?.value || "All Status";
      const creditStatus = creditFilter?.value || "";
      rows.forEach((row) => {
        const quantity = Number(row.dataset.stock);
        const matchesCategory = category === "All Categories" || row.dataset.category === category;
        const matchesStock = stock === "All Status"
          || (stock === "In stock" && quantity >= 8)
          || (stock === "Low stock" && quantity > 0 && quantity < 8)
          || (stock === "Out of stock" && quantity === 0);
        row.hidden = !(
          row.textContent.toLowerCase().includes(query)
          && matchesCategory
          && matchesStock
          && (!creditStatus || row.dataset.creditStatus === creditStatus)
        );
      });
    };
    input.addEventListener("input", filterRows);
    categoryFilter?.addEventListener("change", filterRows);
    stockFilter?.addEventListener("change", filterRows);
    creditFilter?.addEventListener("change", filterRows);
  });
  document.querySelectorAll(".audit-filters [data-table-search]").forEach((input) => {
    input.addEventListener("input", () => {
      const query = input.value.trim().toLowerCase();
      document.querySelectorAll(".timeline-event").forEach((event) => {
        event.hidden = !event.textContent.toLowerCase().includes(query);
      });
    });
  });
  document.querySelectorAll("[data-role-filter]").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".tab-button").forEach((tab) => tab.classList.toggle("active", tab === button));
      document.querySelectorAll("[data-role]").forEach((row) => {
        row.hidden = row.dataset.role !== button.dataset.roleFilter;
      });
    });
  });
  document.querySelector(".tab-button.active")?.addEventListener("click", () => {
    document.querySelectorAll("[data-role]").forEach((row) => { row.hidden = false; });
  });

  document.querySelectorAll(".timeline-event").forEach((event) => {
    event.addEventListener("click", () => {
      const panel = document.querySelector(".event-details");
      if (!panel) return;
      const copy = event.querySelector(".timeline-copy");
      const title = copy?.querySelector("strong")?.textContent || "Activity";
      const description = copy?.querySelector("small")?.textContent || "";
      const time = copy?.querySelector("span")?.textContent || "";
      const tag = event.querySelector(".category-tag")?.textContent || "";
      panel.innerHTML = `<span class="eyebrow">EVENT DETAILS</span><span class="detail-icon"><i class="bi bi-journal-check"></i></span><strong></strong><p></p><div class="detail-rule"></div><span class="event-meta"></span>`;
      panel.querySelector("strong").textContent = title;
      panel.querySelector("p").textContent = description;
      panel.querySelector(".event-meta").textContent = `${tag} · ${time}`;
    });
  });

  const globalSearch = document.getElementById("globalSearch");
  globalSearch?.addEventListener("input", () => {
    const query = globalSearch.value.trim().toLowerCase();
    if (productTiles.length) {
      if (search) search.value = globalSearch.value;
      filterProducts();
    } else if (serverSearchHandler) {
      serverSearchHandler(globalSearch.value);
    } else {
      document.querySelectorAll("[data-table-row]").forEach((row) => {
        row.hidden = !row.textContent.toLowerCase().includes(query);
      });
    }
  });
  document.addEventListener("keydown", (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      globalSearch?.focus();
    }
    if (event.key === "Escape") closeSidebar();
  });

  function drawChart(canvas) {
    const context = canvas.getContext("2d");
    const bounds = canvas.getBoundingClientRect();
    const ratio = window.devicePixelRatio || 1;
    if (!context || bounds.width === 0 || bounds.height === 0) return;
    canvas.width = Math.round(bounds.width * ratio);
    canvas.height = Math.round(bounds.height * ratio);
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    const width = bounds.width;
    const height = bounds.height;
    const pad = { top: 12, right: 5, bottom: 7, left: 54 };
    const graphWidth = width - pad.left - pad.right;
    const graphHeight = height - pad.top - pad.bottom;
    const isReport = canvas.dataset.chart === "reports";
    const readValues = (value) => value
      ? value.split(",").map((number) => Number(number.trim())).filter(Number.isFinite)
      : null;
    const configuredSales = readValues(canvas.dataset.values);
    const configuredPrevious = readValues(canvas.dataset.previousValues);
    const configuredProfit = readValues(canvas.dataset.profitValues);
    const sets = isReport
      ? [
          { values: configuredSales || [0], color: "#f47b20", fill: "rgba(244,123,32,.11)" },
          { values: configuredProfit || [0], color: "#4b8ad7", fill: null },
        ]
      : [
          { values: configuredSales || [0], color: "#f47b20", fill: "rgba(244,123,32,.13)" },
          { values: configuredPrevious || [0], color: "#efbb89", fill: null },
        ];
    const allValues = sets.flatMap((set) => set.values);
    const dataMinimum = Math.min(0, ...allValues);
    const dataMaximum = Math.max(0, ...allValues);
    const rawStep = (dataMaximum - dataMinimum) / 3 || 1;
    const magnitude = 10 ** Math.floor(Math.log10(rawStep));
    const normalizedStep = rawStep / magnitude;
    const step = (normalizedStep <= 1 ? 1 : normalizedStep <= 2 ? 2 : normalizedStep <= 5 ? 5 : 10) * magnitude;
    const axisMinimum = dataMinimum < 0 ? Math.floor(dataMinimum / step) * step : 0;
    const axisMaximum = dataMaximum > 0 ? Math.ceil(dataMaximum / step) * step : step;
    const tickCount = Math.max(1, Math.round((axisMaximum - axisMinimum) / step));
    const formatAxisValue = (value) => {
      const absolute = Math.abs(value);
      if (absolute >= 1000000) return `GHC ${(value / 1000000).toFixed(1)}m`;
      if (absolute >= 10000) return `GHC ${(value / 1000).toFixed(0)}k`;
      if (absolute >= 1000) return `GHC ${(value / 1000).toFixed(1)}k`;
      return `GHC ${Math.round(value).toLocaleString()}`;
    };
    context.font = "9px Segoe UI, sans-serif";
    context.textBaseline = "middle";
    context.strokeStyle = "#eef1f5";
    context.fillStyle = "#4f5d70";
    context.lineWidth = 1;
    for (let index = 0; index <= tickCount; index += 1) {
      const value = axisMaximum - step * index;
      const y = pad.top + (graphHeight * index) / tickCount;
      context.beginPath();
      context.moveTo(pad.left, y);
      context.lineTo(width - pad.right, y);
      context.stroke();
      context.textAlign = "right";
      context.fillText(formatAxisValue(value), pad.left - 7, y);
    }
    sets.forEach((set) => {
      if (!set.values.length) return;
      const points = set.values.map((value, index) => ({
        x: set.values.length === 1
          ? pad.left + graphWidth / 2
          : pad.left + (graphWidth * index) / (set.values.length - 1),
        y: pad.top + graphHeight - ((value - axisMinimum) / (axisMaximum - axisMinimum)) * graphHeight,
      }));
      context.beginPath();
      points.forEach((point, index) => {
        if (index === 0) context.moveTo(point.x, point.y);
        else context.lineTo(point.x, point.y);
      });
      if (set.fill && points.length > 1) {
        const zeroY = pad.top + graphHeight - ((0 - axisMinimum) / (axisMaximum - axisMinimum)) * graphHeight;
        context.lineTo(points[points.length - 1].x, zeroY);
        context.lineTo(points[0].x, zeroY);
        context.closePath();
        context.fillStyle = set.fill;
        context.fill();
      }
      context.beginPath();
      points.forEach((point, index) => {
        if (index === 0) context.moveTo(point.x, point.y);
        else context.lineTo(point.x, point.y);
      });
      context.strokeStyle = set.color;
      context.lineWidth = 2;
      context.lineJoin = "round";
      context.lineCap = "round";
      context.stroke();
      if (points.length === 1) {
        context.beginPath();
        context.arc(points[0].x, points[0].y, 2.5, 0, Math.PI * 2);
        context.fillStyle = set.color;
        context.fill();
      }
    });
  }
  const charts = [...document.querySelectorAll(".line-chart")];
  const redrawCharts = () => charts.forEach(drawChart);
  redrawCharts();
  if ("ResizeObserver" in window) {
    const observer = new ResizeObserver(redrawCharts);
    charts.forEach((chart) => observer.observe(chart.parentElement));
  } else {
    window.addEventListener("resize", redrawCharts);
  }
})();
