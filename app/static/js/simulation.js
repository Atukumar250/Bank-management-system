(() => {
  const byId = id => document.getElementById(id);
  const dashboard = byId('simulation');
  const storageKey = 'bankms-simulation-v1';
  const money = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' });
  const dateFormat = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
  const formatMoney = cents => money.format(cents / 100);
  const minimum = { SAVINGS: 50000, CURRENT: 100000 };
  const actions = { deposit: 'Deposit', withdraw: 'Withdraw', transfer: 'Transfer', open: 'Open Account', close: 'Close Account' };
  const form = byId('simulation-form');
  const source = byId('simulation-source');
  const target = byId('simulation-target');
  const amountInput = byId('simulation-amount');
  const filter = byId('simulation-filter');
  const accountFilter = byId('simulation-account-filter');
  const customerSelect = byId('simulation-customer');
  const ownerSelect = byId('simulation-owner');
  const ownerName = byId('simulation-owner-name');
  const renameForm = byId('simulation-rename');
  const renameName = byId('simulation-rename-name');
  let customerId;
  let renameId;
  let role;
  let selectedAction;
  let charts;
  let state;

  function record(account, type, amount, date = new Date()) {
    const balance = account.balance + amount;
    if (!Number.isSafeInteger(balance) || balance < 0) throw new Error('Balance is outside the supported range.');
    account.balance = balance;
    state.transactions.push({
      account: account.number, type, amount, balance: account.balance, date: date.toISOString()
    });
  }

  function addActivity(action, accounts, amount = null, date = new Date(), actor = role) {
    state.activity.push({
      action, accounts: accounts.map(account => account.number),
      amount, actor, customerId: actor === 'customer' ? customerId : null, date: date.toISOString()
    });
  }

  function isActive(account) {
    return !account.frozen && !account.closed;
  }

  function updateState(action) {
    const apply = () => {
      let previous = state;
      const previousCustomer = customerId;
      try {
        previous = loadState() || previous;
        state = JSON.parse(JSON.stringify(previous));
        const message = action();
        if (message) {
          localStorage.setItem(storageKey, JSON.stringify(state));
          byId('simulation-storage').hidden = true;
          notify(message);
        } else {
          state = previous;
          customerId = previousCustomer;
        }
      } catch (error) {
        state = previous;
        customerId = previousCustomer;
        notify(error.message || 'Changes could not be saved.', true);
      }
      render();
    };
    if (navigator.locks) {
      return navigator.locks.request(storageKey, apply).catch(() => {
        notify('Could not get exclusive access. Try again.', true);
      });
    }
    apply();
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
      nextCustomerId: 3,
      customers: [
        { id: 1, name: 'Asha Patel' },
        { id: 2, name: 'Ravi Sharma' }
      ],
      transactions: [],
      activity: [],
      accounts: [
        { number: '000000000001', customerId: 1, type: 'SAVINGS', balance: 0, frozen: false },
        { number: '000000000002', customerId: 1, type: 'CURRENT', balance: 0, frozen: false },
        { number: '000000000003', customerId: 2, type: 'SAVINGS', balance: 0, frozen: false }
      ]
    };
    const [savings, current, recipient] = state.accounts;
    record(savings, 'Deposit', 1250000, dayAtOffset(-6));
    record(current, 'Deposit', 600000, dayAtOffset(-5));
    record(recipient, 'Deposit', 750000, dayAtOffset(-4));
    record(savings, 'Withdrawal', -150000, dayAtOffset(-3));
    record(current, 'Withdrawal', -45000, dayAtOffset(-2));
    record(savings, 'Deposit', 320000, dayAtOffset(-1));
    state.activity = activityFromTransactions(state.transactions);
  }

  function activityFromTransactions(transactions) {
    return transactions.map(item => ({
      action: item.type === 'Opening Deposit' ? 'Account opened' : item.type,
      accounts: [item.account],
      amount: Math.abs(item.amount),
      date: item.date,
      actor: 'customer'
    }));
  }

  function loadState() {
    const snapshot = localStorage.getItem(storageKey);
    if (snapshot === null) return null;
    const saved = JSON.parse(snapshot);
    if (!saved || !Array.isArray(saved.accounts) || !Array.isArray(saved.transactions) ||
        !Number.isSafeInteger(saved.nextNumber)) {
      throw new Error('Saved data could not be read. Changes were not saved.');
    }
    if (!Array.isArray(saved.customers)) {
      saved.customers = [];
      const legacyOwners = new Map();
      for (const account of saved.accounts) {
        if (!legacyOwners.has(account.owner)) {
          const customer = { id: saved.customers.length + 1, name: account.owner };
          saved.customers.push(customer);
          legacyOwners.set(account.owner, customer.id);
        }
        account.customerId = legacyOwners.get(account.owner);
        delete account.owner;
      }
      saved.nextCustomerId = saved.customers.length + 1;
    }
    if (!Array.isArray(saved.activity)) saved.activity = activityFromTransactions(saved.transactions);
    if (!Number.isSafeInteger(saved.nextCustomerId)) {
      throw new Error('Saved customer records could not be read.');
    }
    return saved;
  }

  function notify(message, error = false) {
    const status = byId('simulation-message');
    status.className = 'alert ' + (error ? 'alert-danger' : 'alert-success');
    status.textContent = message;
    status.hidden = false;
  }

  function customerAccounts() {
    return state.accounts.filter(account => account.customerId === customerId);
  }

  function customerName(id) {
    return state.customers.find(customer => customer.id === id)?.name || 'Unknown customer';
  }

  function updateOwnerInput() {
    const visible = selectedAction === 'open' && ownerSelect.value === 'new';
    byId('simulation-owner-name-row').hidden = !visible;
    ownerName.disabled = !visible;
    ownerName.required = visible;
  }

  function optionList(select, accounts) {
    const previous = select.value;
    select.replaceChildren(...accounts.map(account =>
      new Option(account.number + ' · ' + customerName(account.customerId) + ' · ' + account.type, account.number)
    ));
    if (accounts.some(account => account.number === previous)) select.value = previous;
  }

  function updateTargets() {
    optionList(target, state.accounts.filter(account => isActive(account) && account.number !== source.value));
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
    byId('simulation-owner-row').hidden = action !== 'open';
    ownerSelect.disabled = action !== 'open';
    updateOwnerInput();
    byId('simulation-type-row').hidden = action !== 'open';
    byId('simulation-type').disabled = action !== 'open';
    byId('simulation-amount-row').hidden = action === 'close';
    amountInput.disabled = action === 'close';
    optionList(source, customerAccounts().filter(isActive));
    updateTargets();
    (action === 'close' ? source : amountInput).focus();
  }

  function completeAction(event) {
    event.preventDefault();
    if (role !== 'customer') return;
    const action = selectedAction;
    const selectedCustomer = customerId;
    const sourceNumber = source.value;
    const targetNumber = target.value;
    const type = byId('simulation-type').value;
    const openingForNewCustomer = ownerSelect.value === 'new';
    const name = ownerName.value.trim();
    const amount = Math.round(Number(amountInput.value) * 100);

    updateState(() => {
      customerId = selectedCustomer;
      if (action !== 'close' &&
          (!Number.isSafeInteger(amount) || amount < 1 || amount > 100000000000)) {
        return notify('Enter an amount between ₹0.01 and ₹1,000,000,000.', true);
      }
      if (action === 'open') {
        if (!Object.hasOwn(minimum, type)) return notify('Choose a supported account type.', true);
        if (amount < minimum[type]) return notify('Opening deposit must be at least ' + formatMoney(minimum[type]) + '.', true);
        if (openingForNewCustomer) {
          if (!name || name.length > 150) return notify('Enter a customer name of up to 150 characters.', true);
          customerId = state.nextCustomerId++;
          state.customers.push({ id: customerId, name });
        } else if (!state.customers.some(customer => customer.id === customerId)) {
          return notify('Select a customer or create a new one.', true);
        }
        const number = String(state.nextNumber++).padStart(12, '0');
        const account = { number, customerId, type, balance: 0, frozen: false };
        state.accounts.push(account);
        record(account, 'Opening Deposit', amount);
        addActivity('Account opened', [account], amount);
      } else {
        const account = customerAccounts().find(item => item.number === sourceNumber && isActive(item));
        if (!account) return notify('Select an active account.', true);
        if (action === 'close') {
          if (!closeAccount(account)) return;
        } else {
          if (action !== 'deposit' && account.balance - amount < minimum[account.type]) {
            return notify('This account must keep at least ' + formatMoney(minimum[account.type]) + '.', true);
          }
          if (action === 'transfer') {
            const recipient = state.accounts.find(item => item.number === targetNumber && isActive(item) && item !== account);
            if (!recipient) return notify('Select a different active recipient account.', true);
            const date = new Date();
            record(account, 'Transfer Out', -amount, date);
            record(recipient, 'Transfer In', amount, date);
            addActivity('Transfer', [account, recipient], amount, date);
          } else {
            const transaction = action === 'withdraw' ? 'Withdrawal' : 'Deposit';
            record(account, transaction, action === 'withdraw' ? -amount : amount);
            addActivity(transaction, [account], amount);
          }
        }
      }
      form.hidden = true;
      return actions[action] + ' completed.';
    });
  }

  function closeAccount(account) {
    const payout = account.balance;
    if (!window.confirm('Close account ' + account.number + ' and pay out its ' + formatMoney(payout) + ' balance?')) {
      return false;
    }
    if (payout) record(account, 'Closing Payout', -payout);
    account.closed = true;
    addActivity('Account closed', [account], payout);
    return true;
  }

  function setRow(values) {
    const row = document.createElement('tr');
    for (const value of values) row.insertCell().append(value);
    return row;
  }

  function accountButton(label, css, account, action) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'btn btn-sm ' + css;
    button.textContent = label;
    button.setAttribute('aria-label', label + ' account ' + account.number);
    button.addEventListener('click', action);
    return button;
  }

  function renderAccounts(accounts) {
    const rows = accounts.map(account => {
      const badge = document.createElement('span');
      badge.className = 'badge ' + (account.closed ? 'bg-secondary' : account.frozen ? 'bg-warning text-dark' : 'bg-success');
      badge.textContent = account.closed ? 'Closed' : account.frozen ? 'Frozen' : 'Active';
      const row = setRow([account.number, customerName(account.customerId), account.type, formatMoney(account.balance), badge]);
      const controls = document.createElement('div');
      controls.className = 'd-flex flex-wrap gap-2';
      controls.append(accountButton('View activity for', 'btn-outline-primary', account, () => {
        accountFilter.value = account.number;
        renderActivity();
        renderHistory();
        accountFilter.focus();
      }));
      if (role === 'admin') {
        controls.append(accountButton('Edit customer', 'btn-outline-secondary', account, () => {
          renameId = account.customerId;
          renameName.value = customerName(renameId);
          renameForm.hidden = false;
          renameName.focus();
        }));
      }
      if (role === 'admin' && !account.closed) {
        controls.append(accountButton(account.frozen ? 'Unfreeze' : 'Freeze', 'btn-outline-warning', account, () => {
          updateState(() => {
            const current = state.accounts.find(item => item.number === account.number);
            if (!current || current.closed || current.frozen !== account.frozen) return;
            current.frozen = !current.frozen;
            const action = current.frozen ? 'Account frozen' : 'Account unfrozen';
            addActivity(action, [current]);
            return action + ' (' + current.number + ').';
          });
        }));
        if (isActive(account)) {
          controls.append(accountButton('Close', 'btn-outline-secondary', account, () => {
            updateState(() => {
              const current = state.accounts.find(item => item.number === account.number && isActive(item));
              if (!current || !closeAccount(current)) return;
              return 'Account closed (' + current.number + ').';
            });
          }));
        }
      }
      row.insertCell().append(controls);
      return row;
    });
    byId('simulation-accounts').replaceChildren(...rows);
  }

  function renderActivity() {
    const owned = new Set(customerAccounts().map(account => account.number));
    const rows = state.activity.filter(event =>
      (role === 'admin' || event.accounts.some(number => owned.has(number))) &&
      (!accountFilter.value || event.accounts.includes(accountFilter.value))
    ).reverse().map(event => setRow([
      dateFormat.format(new Date(event.date)),
      event.actor === 'admin' ? 'Admin' : event.customerId ? customerName(event.customerId) : 'Customer',
      event.action,
      event.accounts.join(event.action === 'Transfer' ? ' → ' : ', '),
      event.amount === null ? '—' : formatMoney(event.amount)
    ]));
    if (!rows.length) {
      const empty = setRow(['No matching account activity.']);
      empty.cells[0].colSpan = 5;
      rows.push(empty);
    }
    byId('simulation-activity').replaceChildren(...rows);
  }

  function visibleTransactions() {
    const numbers = new Set(customerAccounts().map(account => account.number));
    return state.transactions.filter(transaction =>
      (role === 'admin' || numbers.has(transaction.account)) &&
      (!accountFilter.value || transaction.account === accountFilter.value) &&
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
    const closed = accounts.filter(account => account.closed).length;
    const deposits = state.transactions.filter(item => item.type.endsWith('Deposit'));
    const stats = role === 'admin' ? [
      ['Customers', state.customers.length],
      ['Total Deposits', formatMoney(deposits.reduce((sum, item) => sum + item.amount, 0))],
      ['Total Accounts', accounts.length],
      ['Frozen Accounts', frozen],
      ['Closed Accounts', closed]
    ] : [
      ['Total Balance', formatMoney(accounts.reduce((sum, account) => sum + account.balance, 0))],
      ['Active Accounts', accounts.length - frozen - closed],
      ['Frozen Accounts', frozen],
      ['Closed Accounts', closed]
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
    const closed = state.accounts.filter(account => account.closed).length;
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
          type: 'doughnut', options, data: { labels: ['Active', 'Frozen', 'Closed'], datasets: [
            { backgroundColor: ['#2563eb', '#f59e0b', '#64748b'], data: [] }
          ] }
        })
      };
    }
    charts.volume.data.labels = labels;
    charts.volume.data.datasets[0].data = totals.map(pair => pair[0]);
    charts.volume.data.datasets[1].data = totals.map(pair => pair[1]);
    charts.status.data.datasets[0].data = [state.accounts.length - frozen - closed, frozen, closed];
    charts.volume.update();
    charts.status.update();
  }

  function render() {
    const admin = role === 'admin';
    if (!state.customers.some(customer => customer.id === customerId)) {
      customerId = state.customers[0]?.id;
    }
    customerSelect.replaceChildren(...state.customers.map(customer =>
      new Option(customer.name + ' · #' + customer.id, String(customer.id))
    ));
    customerSelect.value = String(customerId);
    byId('customer-profile').hidden = admin;
    const accounts = admin ? state.accounts : customerAccounts();
    const title = admin ? 'Admin Dashboard' : 'Customer Dashboard';
    byId('simulation-title').textContent = title;
    document.title = title + ' – BankMS';
    byId('simulation-role').textContent = role.toUpperCase();
    byId('customer-actions').hidden = admin;
    byId('simulation-charts').hidden = !admin || typeof Chart === 'undefined';
    document.querySelectorAll('[data-role-link]').forEach(link => {
      const active = link.dataset.roleLink === role;
      link.classList.toggle('active', active);
      if (active) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    renderStats(accounts);
    const selectedAccount = accountFilter.value;
    optionList(accountFilter, accounts);
    accountFilter.prepend(new Option('All accounts', ''));
    accountFilter.value = accounts.some(account => account.number === selectedAccount) ? selectedAccount : '';
    renderAccounts(accounts);
    renderActivity();
    renderHistory();
    if (admin) renderCharts();
  }

  function switchRole() {
    const requested = location.hash.slice(1);
    role = requested === 'customer' || requested === 'admin' ? requested : dashboard.dataset.role;
    form.hidden = true;
    renameForm.hidden = true;
    byId('simulation-message').hidden = true;
    filter.value = '';
    accountFilter.value = '';
    render();
  }

  resetState();
  try {
    state = loadState() || state;
  } catch {
    byId('simulation-storage').hidden = false;
  }
  document.querySelectorAll('[data-action]').forEach(button => {
    button.addEventListener('click', () => showAction(button.dataset.action));
  });
  window.addEventListener('hashchange', switchRole);
  window.addEventListener('storage', event => {
    if (event.key !== storageKey) return;
    try {
      const saved = loadState();
      if (saved) state = saved;
      else resetState();
      form.hidden = true;
      render();
    } catch {
      notify('Could not load the latest saved data.', true);
    }
  });
  customerSelect.addEventListener('change', () => {
    customerId = Number(customerSelect.value);
    form.hidden = true;
    byId('simulation-message').hidden = true;
    accountFilter.value = '';
    render();
  });
  ownerSelect.addEventListener('change', updateOwnerInput);
  renameForm.addEventListener('submit', event => {
    event.preventDefault();
    const id = renameId;
    const name = renameName.value.trim();
    updateState(() => {
      if (!name || name.length > 150) return notify('Enter a customer name of up to 150 characters.', true);
      const customer = state.customers.find(item => item.id === id);
      if (!customer || customer.name === name) return;
      customer.name = name;
      addActivity('Customer name updated', state.accounts.filter(account => account.customerId === id));
      renameForm.hidden = true;
      return 'Customer name saved.';
    });
  });
  byId('simulation-rename-cancel').addEventListener('click', () => { renameForm.hidden = true; });
  source.addEventListener('change', updateTargets);
  form.addEventListener('submit', completeAction);
  byId('simulation-cancel').addEventListener('click', () => { form.hidden = true; });
  filter.addEventListener('change', renderHistory);
  accountFilter.addEventListener('change', () => {
    renderActivity();
    renderHistory();
  });
  byId('simulation-export').addEventListener('click', exportHistory);
  byId('simulation-reset').addEventListener('click', () => {
    if (!window.confirm('Replace all saved customers, accounts and transactions with the starting data?')) return;
    updateState(() => {
      resetState();
      form.hidden = true;
      filter.value = '';
      accountFilter.value = '';
      return 'Dashboard data reset.';
    });
  });
  switchRole();
})();
