// BankMS – main.js

// Auto-dismiss alerts after 5 s
document.addEventListener('DOMContentLoaded', function () {
  setTimeout(function () {
    document.querySelectorAll('.alert.alert-dismissible').forEach(function (el) {
      var bsAlert = bootstrap.Alert.getOrCreateInstance(el);
      bsAlert.close();
    });
  }, 5000);

  // Confirm before submit on destructive actions
  document.querySelectorAll('form[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      if (!confirm(form.dataset.confirm)) {
        e.preventDefault();
      }
    });
  });

  // Transfer confirmation modal trigger
  var transferForm = document.getElementById('transferForm');
  if (transferForm) {
    transferForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var amount = document.getElementById('amount').value;
      var dest   = document.getElementById('to_account_number').value;
      document.getElementById('confirmAmount').textContent = parseFloat(amount).toLocaleString('en-IN', {minimumFractionDigits:2});
      document.getElementById('confirmDest').textContent   = dest;
      var modal = new bootstrap.Modal(document.getElementById('confirmTransferModal'));
      modal.show();
    });
    document.getElementById('confirmTransferBtn').addEventListener('click', function () {
      transferForm.submit();
    });
  }
});
