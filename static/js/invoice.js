/**
 * Invoice form — dynamic line items + live totals
 */
(function () {
  'use strict';

  // ── Helpers ────────────────────────────────────────────────────────────────

  function fmt(n) {
    return '$' + parseFloat(n || 0).toLocaleString('en-US', {
      minimumFractionDigits: 2, maximumFractionDigits: 2
    });
  }

  function val(el) {
    return parseFloat(el.value) || 0;
  }

  // ── Recalculate all totals ─────────────────────────────────────────────────

  function recalcAll() {
    var rows = document.querySelectorAll('.item-row');
    var subtotal = 0;

    rows.forEach(function (row) {
      var qty   = val(row.querySelector('.qty-input'));
      var price = val(row.querySelector('.price-input'));
      var line  = qty * price;
      subtotal += line;

      var totalCell = row.querySelector('.row-total');
      if (totalCell) totalCell.textContent = fmt(line);
    });

    var taxRate = parseFloat(document.getElementById('tax_rate').value) || 0;
    var tax     = subtotal * (taxRate / 100);
    var total   = subtotal + tax;

    var elSub  = document.getElementById('display-subtotal');
    var elTR   = document.getElementById('display-tax-rate');
    var elTax  = document.getElementById('display-tax');
    var elTot  = document.getElementById('display-total');

    if (elSub)  elSub.textContent  = fmt(subtotal);
    if (elTR)   elTR.textContent   = taxRate % 1 === 0 ? taxRate : taxRate.toFixed(1);
    if (elTax)  elTax.textContent  = fmt(tax);
    if (elTot)  elTot.textContent  = fmt(total);
  }

  // expose for inline onload call in template
  window.recalcAll = recalcAll;

  // ── Add item row ──────────────────────────────────────────────────────────

  function addRow() {
    var tbody = document.getElementById('items-body');
    if (!tbody) return;

    var tr = document.createElement('tr');
    tr.className = 'item-row';
    tr.innerHTML =
      '<td><input type="text" name="description" required class="input" placeholder="Service description" /></td>' +
      '<td><input type="number" name="quantity" value="1" min="0.01" step="any" required class="input input-num qty-input" /></td>' +
      '<td><input type="number" name="unit_price" min="0" step="0.01" required class="input input-num price-input" placeholder="0.00" /></td>' +
      '<td class="row-total">$0.00</td>' +
      '<td><button type="button" class="btn-remove" title="Remove">✕</button></td>';

    tbody.appendChild(tr);
    tr.querySelector('input[name="description"]').focus();
    attachRowListeners(tr);
  }

  // ── Remove item row ───────────────────────────────────────────────────────

  function removeRow(btn) {
    var rows = document.querySelectorAll('.item-row');
    if (rows.length <= 1) {
      // clear instead of remove
      var row = btn.closest('.item-row');
      row.querySelector('input[name="description"]').value  = '';
      row.querySelector('.qty-input').value                 = '1';
      row.querySelector('.price-input').value               = '';
      row.querySelector('.row-total').textContent           = '$0.00';
      recalcAll();
      return;
    }
    btn.closest('.item-row').remove();
    recalcAll();
  }

  // ── Attach listeners to a row ─────────────────────────────────────────────

  function attachRowListeners(row) {
    row.querySelectorAll('.qty-input, .price-input').forEach(function (inp) {
      inp.addEventListener('input', recalcAll);
    });
    var removeBtn = row.querySelector('.btn-remove');
    if (removeBtn) {
      removeBtn.addEventListener('click', function () { removeRow(removeBtn); });
    }
  }

  // ── Boot ──────────────────────────────────────────────────────────────────

  document.addEventListener('DOMContentLoaded', function () {
    var addBtn   = document.getElementById('add-item');
    var taxInput = document.getElementById('tax_rate');

    if (addBtn)   addBtn.addEventListener('click', addRow);
    if (taxInput) taxInput.addEventListener('input', recalcAll);

    // Attach to all pre-existing rows
    document.querySelectorAll('.item-row').forEach(attachRowListeners);

    recalcAll();
  });
})();
