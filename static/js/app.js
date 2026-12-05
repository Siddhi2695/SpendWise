(() => {
  const CHART_COLORS = [
    "#059669",
    "#2563eb",
    "#d97706",
    "#7c3aed",
    "#db2777",
    "#0891b2",
    "#65a30d",
    "#dc2626",
  ];

  const bodyEl = document.body;
  const defaultMonth = bodyEl.dataset.defaultMonth;
  const initialNotice = bodyEl.dataset.sessionNotice;
  const sessionDays = bodyEl.dataset.sessionDays || "90";
  const storageMode = bodyEl.dataset.storageMode || "sqlite";

  let activeMonth = defaultMonth;
  let latestPayload = null;
  let categoryChart = null;
  let monthlyChart = null;
  let toastTimer = null;

  // DOM References
  const monthInput = document.getElementById("month-input");
  const savedMonthsSelect = document.getElementById("saved-months-select");
  const sessionBanner = document.getElementById("session-banner");
  const sessionBannerTitle = document.getElementById("session-banner-title");
  const sessionBannerText = document.getElementById("session-banner-text");
  const recoverSessionBtn = document.getElementById("recover-session-btn");
  const dismissBannerBtn = document.getElementById("dismiss-banner-btn");
  const toastEl = document.getElementById("toast-message");

  const activeMonthLabel = document.getElementById("active-month-label");
  const greetingName = document.getElementById("greeting-name");
  const budgetStatusPill = document.getElementById("budget-status-pill");
  const sessionBadgeText = document.getElementById("session-badge-text");

  const kpiIncome = document.getElementById("kpi-income");
  const kpiIncomeMonth = document.getElementById("kpi-income-month");
  const kpiExpenses = document.getElementById("kpi-expenses");
  const kpiExpenseCount = document.getElementById("kpi-expense-count");
  const kpiBalance = document.getElementById("kpi-balance");
  const kpiBalanceNote = document.getElementById("kpi-balance-note");
  const kpiSavings = document.getElementById("kpi-savings");
  const savingsProgressBar = document.getElementById("savings-progress-bar");

  const budgetForm = document.getElementById("budget-form");
  const displayNameInput = document.getElementById("display-name-input");
  const monthlyIncomeInput = document.getElementById("monthly-income-input");

  const expenseForm = document.getElementById("expense-form");
  const expenseFormTitle = document.getElementById("expense-form-title");
  const editingExpenseIdInput = document.getElementById("editing-expense-id");
  const expenseCategoryInput = document.getElementById("expense-category-input");
  const expenseAmountInput = document.getElementById("expense-amount-input");
  const expenseNoteInput = document.getElementById("expense-note-input");
  const submitExpenseBtn = document.getElementById("submit-expense-btn");
  const cancelEditBtn = document.getElementById("cancel-edit-btn");
  const expenseFilterInput = document.getElementById("expense-filter-input");

  const chartMonthLabel = document.getElementById("chart-month-label");
  const categoryBreakdownList = document.getElementById("category-breakdown-list");
  const categoryChartEmpty = document.getElementById("category-chart-empty");
  const monthlyChartEmpty = document.getElementById("monthly-chart-empty");

  const expensesTableBody = document.getElementById("expenses-table-body");
  const expensesEmptyState = document.getElementById("expenses-empty-state");
  const monthsHistoryBody = document.getElementById("months-history-body");

  const exportCsvBtn = document.getElementById("export-csv-btn");
  const themeToggleBtn = document.getElementById("theme-toggle-btn");
  const sessionInfoBtn = document.getElementById("session-info-btn");
  const sessionModal = document.getElementById("session-modal");
  const closeModalBtn = document.getElementById("close-modal-btn");
  const modalDoneBtn = document.getElementById("modal-done-btn");
  const resetSessionBtn = document.getElementById("reset-session-btn");
  const modalSessionId = document.getElementById("modal-session-id");
  const modalStorageMode = document.getElementById("modal-storage-mode");

  function formatMonthLabel(monthKey) {
    const parts = (monthKey || "").split("-");
    if (parts.length !== 2) return monthKey;
    const year = Number(parts[0]);
    const monthIndex = Number(parts[1]) - 1;
    const date = new Date(Date.UTC(year, monthIndex, 1));
    return date.toLocaleDateString("en-US", {
      month: "long",
      year: "numeric",
      timeZone: "UTC",
    });
  }

  function showToast(message, type = "success") {
    toastEl.textContent = message;
    toastEl.className = `toast toast-${type}`;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toastEl.classList.add("hidden");
    }, 3200);
  }

  function showSessionBanner(title, text, { isWarning = false, showRecover = false } = {}) {
    sessionBannerTitle.textContent = title;
    sessionBannerText.textContent = text;
    sessionBanner.classList.remove("hidden", "alert-warning");
    if (isWarning) sessionBanner.classList.add("alert-warning");
    recoverSessionBtn.classList.toggle("hidden", !showRecover);
  }

  function applyInitialNotices() {
    if (storageMode === "ephemeral_tmp") {
      showSessionBanner(
        "Temporary Storage Notice",
        "DATABASE_URL is not configured, so production is using temporary storage. Connect Supabase PostgreSQL in your environment variables for permanent persistence.",
        { isWarning: true }
      );
      return;
    }

    if (initialNotice === "expired") {
      showSessionBanner(
        "Previous Anonymous Session Expired",
        `Your previous session expired after ${sessionDays} days of inactivity. A new private SpendWise profile has been created for this browser.`,
        { isWarning: true }
      );
    } else if (initialNotice === "invalid") {
      showSessionBanner(
        "New Anonymous Session Started",
        "Your previous browser session could not be restored (cookies or browser data may have been cleared). A fresh private workspace is ready.",
        { isWarning: true }
      );
    } else if (initialNotice === "new") {
      showSessionBanner(
        "Private Anonymous Session Active",
        `No login required! Your records are saved privately to this browser for ${sessionDays} days of activity. Clearing browser data/cookies will remove access to this profile.`
      );
    }
  }

  async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });

    const data = await response.json().catch(() => ({}));

    if (response.status === 401 && data.session_expired) {
      showSessionBanner(
        "Session Expired or Browser Data Cleared",
        data.error ||
          "Your anonymous session expired or cookies were cleared. Click 'Start New Session' to create a fresh private profile.",
        { isWarning: true, showRecover: true }
      );
      showToast("Anonymous session expired.", "error");
      throw new Error(data.error || "Session expired");
    }

    if (!response.ok) {
      throw new Error(data.error || "Something went wrong.");
    }
    return data;
  }

  async function startFreshSession() {
    try {
      const data = await apiRequest(`/api/session/start?month=${encodeURIComponent(activeMonth)}`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      sessionBanner.classList.add("hidden");
      cancelEditMode();
      renderDashboard(data);
      showToast("Started a fresh private SpendWise profile.");
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  function renderDashboard(payload) {
    latestPayload = payload;
    activeMonth = payload.active_month;
    monthInput.value = activeMonth;

    const { session, summary, categories, expenses, months_history: history } = payload;

    // Session & header details
    sessionBadgeText.textContent = `Private #${session.visitor_id_prefix}`;
    modalSessionId.textContent = session.visitor_id_prefix;
    modalStorageMode.textContent =
      session.storage_mode === "postgres" ? "Supabase PostgreSQL" : "Local SQLite";

    const readableMonth = formatMonthLabel(activeMonth);
    activeMonthLabel.textContent = readableMonth;
    chartMonthLabel.textContent = readableMonth;
    kpiIncomeMonth.textContent = readableMonth;
    greetingName.textContent = session.display_name;

    displayNameInput.value = session.display_name;
    monthlyIncomeInput.value = summary.monthly_income;

    // Budget status pill
    budgetStatusPill.textContent = summary.status.message;
    budgetStatusPill.className = `budget-pill tone-${summary.status.tone}`;

    // KPI Cards
    kpiIncome.textContent = summary.formatted_income;
    kpiExpenses.textContent = summary.formatted_expenses;
    kpiExpenseCount.textContent = `${summary.category_count} ${
      summary.category_count === 1 ? "category" : "categories"
    } · ${summary.entry_count} ${summary.entry_count === 1 ? "entry" : "entries"}`;

    kpiBalance.textContent = summary.formatted_balance;
    kpiBalance.classList.toggle("negative", summary.remaining_balance < 0);
    kpiBalanceNote.textContent =
      summary.remaining_balance < 0
        ? "Expenses exceed monthly income"
        : "Income minus expenses";

    kpiSavings.textContent = `${summary.savings_percentage.toFixed(2)}%`;
    const clampedPct = Math.max(0, Math.min(100, summary.savings_percentage));
    savingsProgressBar.style.width = `${clampedPct}%`;

    renderSavedMonthsSelect(history, activeMonth);
    renderCategorySection(categories);
    renderExpensesTable(expenses);
    renderMonthsHistory(history, activeMonth);
    renderMonthlyChart(history);
  }

  function renderSavedMonthsSelect(history, currentMonth) {
    savedMonthsSelect.textContent = "";
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "Jump to Month...";
    savedMonthsSelect.appendChild(placeholder);

    history.forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m.month_key;
      opt.textContent = `${formatMonthLabel(m.month_key)} (${m.formatted_balance})`;
      if (m.month_key === currentMonth) opt.selected = true;
      savedMonthsSelect.appendChild(opt);
    });
  }

  function renderCategorySection(categories) {
    categoryBreakdownList.textContent = "";
    const canvas = document.getElementById("category-chart");

    if (!categories.length) {
      categoryChartEmpty.classList.remove("hidden");
      canvas.classList.add("hidden");
      if (categoryChart) {
        categoryChart.destroy();
        categoryChart = null;
      }
      return;
    }

    categoryChartEmpty.classList.add("hidden");
    canvas.classList.remove("hidden");

    categories.forEach((item, idx) => {
      const li = document.createElement("li");
      li.className = "category-item";

      const left = document.createElement("div");
      left.className = "category-name-wrap";
      const swatch = document.createElement("span");
      swatch.className = "category-swatch";
      swatch.style.backgroundColor = CHART_COLORS[idx % CHART_COLORS.length];
      const nameSpan = document.createElement("span");
      nameSpan.textContent = item.category;
      left.append(swatch, nameSpan);

      const right = document.createElement("div");
      const amtSpan = document.createElement("span");
      amtSpan.className = "category-amount";
      amtSpan.textContent = item.formatted_amount;
      const shareSpan = document.createElement("span");
      shareSpan.className = "category-share";
      shareSpan.textContent = `${item.share_percentage}%`;
      right.append(amtSpan, shareSpan);

      li.append(left, right);
      categoryBreakdownList.appendChild(li);
    });

    if (typeof Chart !== "undefined") {
      if (categoryChart) categoryChart.destroy();
      categoryChart = new Chart(canvas, {
        type: "doughnut",
        data: {
          labels: categories.map((c) => c.category),
          datasets: [
            {
              data: categories.map((c) => c.amount),
              backgroundColor: categories.map((_, idx) => CHART_COLORS[idx % CHART_COLORS.length]),
              borderWidth: 2,
              borderColor: getComputedStyle(document.body).getPropertyValue("--surface").trim(),
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "64%",
          plugins: {
            legend: { display: false },
          },
        },
      });
    }
  }

  function renderMonthlyChart(history) {
    const canvas = document.getElementById("monthly-chart");
    const hasActivity = history.some((m) => m.monthly_income > 0 || m.total_expenses > 0);

    if (!hasActivity) {
      monthlyChartEmpty.classList.remove("hidden");
      canvas.classList.add("hidden");
      if (monthlyChart) {
        monthlyChart.destroy();
        monthlyChart = null;
      }
      return;
    }

    monthlyChartEmpty.classList.add("hidden");
    canvas.classList.remove("hidden");

    const chronological = [...history].slice(0, 6).reverse();
    const mutedColor = getComputedStyle(document.body).getPropertyValue("--text-muted").trim();

    if (typeof Chart !== "undefined") {
      if (monthlyChart) monthlyChart.destroy();
      monthlyChart = new Chart(canvas, {
        type: "bar",
        data: {
          labels: chronological.map((m) => m.month_key),
          datasets: [
            {
              label: "Income (₹)",
              data: chronological.map((m) => m.monthly_income),
              backgroundColor: "#2563eb",
              borderRadius: 6,
            },
            {
              label: "Expenses (₹)",
              data: chronological.map((m) => m.total_expenses),
              backgroundColor: "#059669",
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            x: { ticks: { color: mutedColor }, grid: { display: false } },
            y: { beginAtZero: true, ticks: { color: mutedColor } },
          },
          plugins: {
            legend: { labels: { color: mutedColor } },
          },
        },
      });
    }
  }

  function renderExpensesTable(expenses) {
    expensesTableBody.textContent = "";
    const filterTerm = expenseFilterInput.value.trim().toLowerCase();
    const visibleExpenses = expenses.filter(
      (item) =>
        !filterTerm ||
        item.category.toLowerCase().includes(filterTerm) ||
        item.note.toLowerCase().includes(filterTerm)
    );

    if (!visibleExpenses.length) {
      expensesEmptyState.classList.remove("hidden");
      expensesEmptyState.textContent = expenses.length
        ? "No matching expenses found."
        : "No expenses recorded for this month yet.";
      return;
    }

    expensesEmptyState.classList.add("hidden");

    visibleExpenses.forEach((entry) => {
      const tr = document.createElement("tr");

      const catTd = document.createElement("td");
      const strong = document.createElement("strong");
      strong.textContent = entry.category;
      catTd.appendChild(strong);

      const noteTd = document.createElement("td");
      noteTd.textContent = entry.note || "—";

      const amtTd = document.createElement("td");
      amtTd.className = "num-col";
      amtTd.textContent = entry.formatted_amount;

      const actionsTd = document.createElement("td");
      actionsTd.className = "actions-col";
      const wrap = document.createElement("div");
      wrap.className = "row-actions";

      const editBtn = document.createElement("button");
      editBtn.type = "button";
      editBtn.className = "icon-action";
      editBtn.textContent = "Edit";
      editBtn.addEventListener("click", () => enterEditMode(entry));

      const deleteBtn = document.createElement("button");
      deleteBtn.type = "button";
      deleteBtn.className = "icon-action icon-action-danger";
      deleteBtn.textContent = "Delete";
      deleteBtn.addEventListener("click", () => handleDeleteExpense(entry.id));

      wrap.append(editBtn, deleteBtn);
      actionsTd.appendChild(wrap);

      tr.append(catTd, noteTd, amtTd, actionsTd);
      expensesTableBody.appendChild(tr);
    });
  }

  function renderMonthsHistory(history, currentMonth) {
    monthsHistoryBody.textContent = "";

    history.forEach((m) => {
      const tr = document.createElement("tr");
      tr.className = "month-row";
      if (m.month_key === currentMonth) tr.classList.add("month-row-active");
      tr.addEventListener("click", () => loadMonth(m.month_key));

      const monthTd = document.createElement("td");
      const strong = document.createElement("strong");
      strong.textContent = formatMonthLabel(m.month_key);
      monthTd.appendChild(strong);

      const incTd = document.createElement("td");
      incTd.className = "num-col";
      incTd.textContent = m.formatted_income;

      const expTd = document.createElement("td");
      expTd.className = "num-col";
      expTd.textContent = m.formatted_expenses;

      const balTd = document.createElement("td");
      balTd.className = "num-col";
      balTd.textContent = m.formatted_balance;

      const statusTd = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = `status-tag tone-${m.status.tone}`;
      badge.textContent = m.status.label;
      statusTd.appendChild(badge);

      tr.append(monthTd, incTd, expTd, balTd, statusTd);
      monthsHistoryBody.appendChild(tr);
    });
  }

  function enterEditMode(entry) {
    editingExpenseIdInput.value = String(entry.id);
    expenseFormTitle.textContent = "Edit Expense";
    submitExpenseBtn.textContent = "Save Changes";
    cancelEditBtn.classList.remove("hidden");
    expenseCategoryInput.value = entry.category;
    expenseAmountInput.value = String(entry.amount);
    expenseNoteInput.value = entry.note || "";
    expenseCategoryInput.focus();
  }

  function cancelEditMode() {
    editingExpenseIdInput.value = "";
    expenseFormTitle.textContent = "Add Expense";
    submitExpenseBtn.textContent = "Add Expense";
    cancelEditBtn.classList.add("hidden");
    expenseForm.reset();
  }

  async function loadMonth(monthKey) {
    try {
      cancelEditMode();
      const data = await apiRequest(`/api/dashboard?month=${encodeURIComponent(monthKey)}`);
      renderDashboard(data);
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  async function handleDeleteExpense(expenseId) {
    try {
      const data = await apiRequest(
        `/api/expenses/${expenseId}?month=${encodeURIComponent(activeMonth)}`,
        { method: "DELETE" }
      );
      if (editingExpenseIdInput.value === String(expenseId)) {
        cancelEditMode();
      }
      renderDashboard(data);
      showToast(data.message || "Expense deleted.");
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  // Event Listeners
  monthInput.addEventListener("change", () => {
    if (monthInput.value) loadMonth(monthInput.value);
  });

  savedMonthsSelect.addEventListener("change", () => {
    if (savedMonthsSelect.value) loadMonth(savedMonthsSelect.value);
  });

  budgetForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const data = await apiRequest("/api/budget", {
        method: "POST",
        body: JSON.stringify({
          month: activeMonth,
          display_name: displayNameInput.value,
          monthly_income: monthlyIncomeInput.value,
        }),
      });
      renderDashboard(data);
      showToast(data.message || "Monthly income saved.");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  expenseForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const editingId = editingExpenseIdInput.value;
    const payloadBody = {
      month: activeMonth,
      category: expenseCategoryInput.value,
      amount: expenseAmountInput.value,
      note: expenseNoteInput.value,
    };

    try {
      const data = editingId
        ? await apiRequest(`/api/expenses/${editingId}`, {
            method: "PUT",
            body: JSON.stringify(payloadBody),
          })
        : await apiRequest("/api/expenses", {
            method: "POST",
            body: JSON.stringify(payloadBody),
          });
      cancelEditMode();
      renderDashboard(data);
      showToast(data.message || "Expense saved.");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  cancelEditBtn.addEventListener("click", cancelEditMode);

  expenseFilterInput.addEventListener("input", () => {
    if (latestPayload) renderExpensesTable(latestPayload.expenses);
  });

  exportCsvBtn.addEventListener("click", () => {
    window.location.href = `/api/export?month=${encodeURIComponent(activeMonth)}`;
  });

  dismissBannerBtn.addEventListener("click", () => {
    sessionBanner.classList.add("hidden");
  });

  recoverSessionBtn.addEventListener("click", startFreshSession);

  sessionInfoBtn.addEventListener("click", () => {
    sessionModal.classList.remove("hidden");
  });

  closeModalBtn.addEventListener("click", () => {
    sessionModal.classList.add("hidden");
  });

  modalDoneBtn.addEventListener("click", () => {
    sessionModal.classList.add("hidden");
  });

  sessionModal.addEventListener("click", (e) => {
    if (e.target === sessionModal) sessionModal.classList.add("hidden");
  });

  resetSessionBtn.addEventListener("click", async () => {
    sessionModal.classList.add("hidden");
    await startFreshSession();
  });

  // Theme Toggle (UI preference only)
  function applyTheme(theme) {
    if (theme === "dark") {
      document.documentElement.setAttribute("data-theme", "dark");
      themeToggleBtn.textContent = "☀️";
    } else {
      document.documentElement.removeAttribute("data-theme");
      themeToggleBtn.textContent = "🌙";
    }
    if (latestPayload) {
      renderCategorySection(latestPayload.categories);
      renderMonthlyChart(latestPayload.months_history);
    }
  }

  const savedTheme = localStorage.getItem("spendwise_theme") || "light";
  applyTheme(savedTheme);

  themeToggleBtn.addEventListener("click", () => {
    const nextTheme =
      document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    localStorage.setItem("spendwise_theme", nextTheme);
    applyTheme(nextTheme);
  });

  // Initial load
  applyInitialNotices();
  loadMonth(defaultMonth);
})();

