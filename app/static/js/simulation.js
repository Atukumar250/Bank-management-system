(() => {
  const byId = id => document.getElementById(id);
  const dashboard = byId('simulation');
  const storageKey = 'bankms-simulation-v1';
  const money = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' });
  const dateFormat = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
  const formatMoney = cents => money.format(cents / 100);
  const minimum = { SAVINGS: 50000, CURRENT: 100000 };
  const actions = { deposit: 'Deposit', withdraw: 'Withdraw', transfer: 'Transfer', open: 'Open Account' };
  const form = byId('simulation-form');
  const source = byId('simulation-source');
  const target = byId('simulation-target');
  const amountInput = byId('simulation-amount');
  const filter = byId('simulation-filter');
  let role;
  let selectedAction;
  let charts;
  let state;

  function record(account, type, amount, date = new Date()) {
    account.balance += amount;
    state.transactions.push({
      account: account.number, type, amount, balance: account.balance, date: date.toISOString()
    });
  }

  function dayAtOffset(offset) {
    const day = new Date();
    day.setDate(day.getDate() + offset);
    day.setHours(0, 0, 0, 0);
    return day;
  }

  function resetState() {
    state = {
      nextNumber: 4,
      transactions: [],
      accounts: [
        { number: '000000000001', owner: 'Asha Patel', type: 'SAVINGS', balance: 0, frozen: false },
        { number: '000000000002', owner: 'Asha Patel', type: 'CURRENT', balance: 0, frozen: false },
        { number: '000000000003', owner: 'Ravi Sharma', type: 'SAVINGS', balance: 0, frozen: false }
      ]
    };
    const [savings, current, recipient] = state.accounts;
    record(savings, 'Deposit', 1250000, dayAtOffset(-6));
    record(current, 'Deposit', 600000, dayAtOffset(-5));
    record(recipient, 'Deposit', 750000, dayAtOffset(-4));
    record(savings, 'Withdrawal', -150000, dayAtOffset(-3));
    record(current, 'Withdrawal', -45000, dayAtOffset(-2));
    record(savings, 'Deposit', 320000, dayAtOffset(-1));
  }

  function loadState() {
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey));
      if (saved && Array.isArray(saved.accounts) && Array.isArray(saved.transactions) &&
          Number.isSafeInteger(saved.nextNumber)) return saved;
    } catch {
      // A clean simulation is available even with browser storage disabled.
    }
    return null;
  }

  function saveState() {
    try {
      localStorage.setItem(storageKey, JSON.stringify(state));
      byId('simulation-storage').hidden = true;
    } catch {
      byId('simulation-storage').hidden = false;
    }
  }

  function notify(message, error = false) {
    const status = byId('simulation-message');
    status.className = 'alert ' + (error ? 'alert-danger' : 'alert-success');
    status.textContent = message;
    status.hidden = false;
  }

  function customerAccounts() {
    return state.accounts.filter(account => account.owner === 'Asha Patel');
  }

  function optionList(select, accounts) {
    const previous = select.value;
    select.replaceChildren(...accounts.map(account =>
      new Option(account.number + ' · ' + account.owner + ' · ' + account.type, account.number)
    ));
    if (accounts.some(account => account.number === previous)) select.value = previous;
  }

  function updateTargets() {
    optionList(target, state.accounts.filter(account => !account.frozen && account.number !== source.value));
  }

  function showAction(action) {
    selectedAction = action;
    form.reset();
    form.hidden = false;
    byId('simulation-message').hidden = true;
    byId('simulation-form-title').textContent = actions[action];
    byId('simulation-submit').textContent = actions[action];
    byId('simulation-source-row').hidden = action === 'open';
    source.disabled = action === 'open';
    byId('simulation-target-row').hidden = action !== 'transfer';
    target.disabled = action !== 'transfer';
    target.required = action === 'transfer';
    byId('simulation-type-row').hidden = action !== 'open';
    byId('simulation-type').disabled = action !== 'open';
    optionList(source, customerAccounts().filter(account => !account.frozen));
    updateTargets();
    amountInput.focus();
  }

  function completeAction(event) {
    event.preventDefault();
    if (role !== 'customer') return;
    const amount = Math.round(Number(amountInput.value) * 100);
    if (!Number.isSafeInteger(amount) || amount < 1 || amount > 100000000000) {
      return notify('Enter an amount between ₹0.01 and ₹1,000,000,000.', true);
    }
    if (selectedAction === 'open') {
      const type = byId('simulation-type').value;
      if (amount < minimum[type]) return notify('Opening deposit must be at least ' + formatMoney(minimum[type]) + '.', true);
      const number = String(state.nextNumber++).padStart(12, '0');
      const account = { number, owner: 'Asha Patel', type, balance: 0, frozen: false };
      state.accounts.push(account);
      record(account, 'Opening Deposit', amount);
    } else {
      const account = customerAccounts().find(item => item.number === source.value && !item.frozen);
      if (!account) return notify('Select an active account.', true);
      if (selectedAction !== 'deposit' && account.balance - amount < minimum[account.type]) {
        return notify('This account must keep at least ' + formatMoney(minimum[account.type]) + '.', true);
      }
      if (selectedAction === 'transfer') {
        const recipient = state.accounts.find(item => item.number === target.value && !item.frozen && item !== account);
        if (!recipient) return notify('Select a different active recipient account.', true);
        const date = new Date();
        record(account, 'Transfer Out', -amount, date);
        record(recipient, 'Transfer In', amount, date);
      } else if (selectedAction === 'withdraw') {
        record(account, 'Withdrawal', -amount);
      } else {
        record(account, 'Deposit', amount);
      }
    }
    form.hidden = true;
    notify(actions[selectedAction] + ' completed with sample funds.');
    saveState();
    render();
  }

  function setRow(values) {
    const row = document.createElement('tr');
    for (const value of values) row.insertCell().append(value);
    return row;
  }

  function renderAccounts(accounts) {
    const rows = accounts.map(account => {
      const badge = document.createElement('span');
      badge.className = 'badge ' + (account.frozen ? 'bg-warning text-dark' : 'bg-success');
      badge.textContent = account.frozen ? 'Frozen' : 'Active';
      const row = setRow([account.number, account.owner, account.type, formatMoney(account.balance), badge]);
      if (role === 'admin') {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'btn btn-sm ' + (account.frozen ? 'btn-outline-success' : 'btn-outline-warning');
        button.textContent = account.frozen ? 'Unfreeze' : 'Freeze';
        button.setAttribute('aria-label', button.textContent + ' account ' + account.number);
        button.addEventListener('click', () => {
          account.frozen = !account.frozen;
          saveState();
          render();
          byId('simulation-accounts').querySelectorAll('button')[accounts.indexOf(account)]?.focus();
          notify('Account ' + account.number + (account.frozen ? ' frozen.' : ' unfrozen.'));
        });
        row.insertCell().append(button);
      }
      return row;
    });
    byId('simulation-accounts').replaceChildren(...rows);
  }

  function visibleTransactions() {
    const numbers = new Set(customerAccounts().map(account => account.number));
    return state.transactions.filter(transaction =>
      (role === 'admin' || numbers.has(transaction.account)) &&
      (!filter.value || transaction.type.startsWith(filter.value))
    ).reverse();
  }

  function renderHistory() {
    const rows = visibleTransactions().map(transaction => setRow([
      dateFormat.format(new Date(transaction.date)), transaction.type, transaction.account,
      formatMoney(transaction.amount), formatMoney(transaction.balance)
    ]));
    if (!rows.length) {
      const row = setRow(['No matching transactions.']);
      row.cells[0].colSpan = 5;
      rows.push(row);
    }
    byId('simulation-history').replaceChildren(...rows);
  }

  function exportHistory() {
    const rows = [['Date', 'Type', 'Account', 'Amount (INR)', 'Balance After (INR)']];
    for (const transaction of visibleTransactions()) {
      rows.push([
        transaction.date, transaction.type, transaction.account,
        (transaction.amount / 100).toFixed(2), (transaction.balance / 100).toFixed(2)
      ]);
    }
    const csv = rows.map(row => row.join(',')).join('\r\n') + '\r\n';
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    const download = document.createElement('a');
    download.href = url;
    download.download = 'bankms-' + role + '-transactions.csv';
    document.body.append(download);
    download.click();
    download.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function renderStats(accounts) {
    const frozen = accounts.filter(account => account.frozen).length;
    const deposits = state.transactions.filter(item => item.type.endsWith('Deposit'));
    const stats = role === 'admin' ? [
      ['Customers', new Set(accounts.map(account => account.owner)).size],
      ['Total Deposits', formatMoney(deposits.reduce((sum, item) => sum + item.amount, 0))],
      ['Total Accounts', accounts.length],
      ['Frozen Accounts', frozen]
    ] : [
      ['Total Balance', formatMoney(accounts.reduce((sum, account) => sum + account.balance, 0))],
      ['Active Accounts', accounts.length - frozen],
      ['Frozen Accounts', frozen]
    ];
    byId('simulation-stats').replaceChildren(...stats.map(([label, value]) => {
      const column = document.createElement('div');
      column.className = 'col-sm-6 col-xl-3';
      const card = document.createElement('div');
      card.className = 'card kpi-card h-100 p-3';
      const heading = document.createElement('div');
      heading.className = 'text-muted small';
      heading.textContent = label;
      const metric = document.createElement('div');
      metric.className = 'fw-bold fs-4';
      metric.textContent = value;
      card.append(heading, metric);
      column.append(card);
      return column;
    }));
  }

  function renderCharts() {
    if (typeof Chart === 'undefined') return;
    const days = Array.from({ length: 8 }, (_, index) => dayAtOffset(index - 6));
    const labels = days.slice(0, -1).map(day => day.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }));
    const totals = labels.map((_, index) => {
      let deposits = 0;
      let withdrawals = 0;
      for (const item of state.transactions) {
        const date = new Date(item.date);
        if (date < days[index] || date >= days[index + 1]) continue;
        if (item.type.endsWith('Deposit')) deposits += item.amount / 100;
        if (item.type === 'Withdrawal') withdrawals -= item.amount / 100;
      }
      return [deposits, withdrawals];
    });
    const frozen = state.accounts.filter(account => account.frozen).length;
    if (!charts) {
      const options = { responsive: true, maintainAspectRatio: false };
      charts = {
        volume: new Chart(byId('simulation-volume'), {
          type: 'bar', options, data: { labels, datasets: [
            { label: 'Deposits', backgroundColor: '#2563eb', data: [] },
            { label: 'Withdrawals', backgroundColor: '#dc2626', data: [] }
          ] }
        }),
        status: new Chart(byId('simulation-status'), {
          type: 'doughnut', options, data: { labels: ['Active', 'Frozen'], datasets: [
            { backgroundColor: ['#2563eb', '#f59e0b'], data: [] }
          ] }
        })
      };
    }
    charts.volume.data.labels = labels;
    charts.volume.data.datasets[0].data = totals.map(pair => pair[0]);
    charts.volume.data.datasets[1].data = totals.map(pair => pair[1]);
    charts.status.data.datasets[0].data = [state.accounts.length - frozen, frozen];
    charts.volume.update();
    charts.status.update();
  }

  function render() {
    const admin = role === 'admin';
    const accounts = admin ? state.accounts : customerAccounts();
    const title = admin ? 'Admin Dashboard' : 'Customer Dashboard';
    byId('simulation-title').textContent = title;
    document.title = title + ' – BankMS';
    byId('simulation-role').textContent = role.toUpperCase();
    byId('customer-actions').hidden = admin;
    byId('simulation-controls-heading').hidden = !admin;
    byId('simulation-charts').hidden = !admin || typeof Chart === 'undefined';
    document.querySelectorAll('[data-role-link]').forEach(link => {
      const active = link.dataset.roleLink === role;
      link.classList.toggle('active', active);
      if (active) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    renderStats(accounts);
    renderAccounts(accounts);
    renderHistory();
    if (admin) renderCharts();
  }

  function switchRole() {
    const requested = location.hash.slice(1);
    role = requested === 'customer' || requested === 'admin' ? requested : dashboard.dataset.role;
    form.hidden = true;
    byId('simulation-message').hidden = true;
    filter.value = '';
    render();
  }

  state = loadState();
  if (!state) resetState();
  saveState();
  document.querySelectorAll('[data-action]').forEach(button => {
    button.addEventListener('click', () => showAction(button.dataset.action));
  });
  window.addEventListener('hashchange', switchRole);
  window.addEventListener('storage', event => {
    if (event.key !== storageKey) return;
    state = loadState();
    if (!state) resetState();
    form.hidden = true;
    render();
  });
  source.addEventListener('change', updateTargets);
  form.addEventListener('submit', completeAction);
  byId('simulation-cancel').addEventListener('click', () => { form.hidden = true; });
  filter.addEventListener('change', renderHistory);
  byId('simulation-export').addEventListener('click', exportHistory);
  byId('simulation-reset').addEventListener('click', () => {
    if (!window.confirm('Reset all sample accounts and transactions?')) return;
    resetState();
    form.hidden = true;
    filter.value = '';
    saveState();
    render();
    notify('Sample data reset.');
  });
  switchRole();
})();
