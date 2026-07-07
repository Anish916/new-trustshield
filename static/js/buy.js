const creditInput = document.getElementById('credit-input');
const creditOutput = document.getElementById('credit-output');
const totalOutput = document.getElementById('total-output');
const subtotalOutput = document.getElementById('subtotal-output');
const checkoutCreditOutput = document.getElementById('checkout-credit-output');
const projectedBalanceOutput = document.getElementById('projected-balance-output');
const buyCreditsButton = document.getElementById('buy-credits-button');
const paymentStatus = document.getElementById('payment-status');

const currentCreditBalance = 0;
const pricePerCredit = 10000;

const razorpayConfig = {
  keyId: 'rzp_test_REPLACE_WITH_KEY_ID',
  businessName: 'CRMpro',
  orderEndpoint: ''
};

function formatNumber(value){
  return Math.round(value).toLocaleString('en-IN');
}

function formatRupees(value){
  return `Rs ${formatNumber(value)}`;
}

function formatCreditLabel(value){
  return `${formatNumber(value)} ${value === 1 ? 'Credit' : 'Credits'}`;
}

function getCreditsToBuy(){
  return Math.max(parseInt(creditInput.value, 10) || 1, 1);
}

function showPaymentStatus(message, tone = 'info'){
  if (!paymentStatus) return;

  paymentStatus.classList.remove('hidden', 'text-secondary', 'text-success-green', 'text-vibrant-red');
  paymentStatus.classList.add(tone === 'success' ? 'text-success-green' : tone === 'error' ? 'text-vibrant-red' : 'text-secondary');
  paymentStatus.innerText = message;
}

function updatePurchaseEstimator(){
  if (!creditInput || !creditOutput) return;

  const creditsToBuy = getCreditsToBuy();
  const totalPayable = creditsToBuy * pricePerCredit;
  const projectedBalance = currentCreditBalance + creditsToBuy;

  creditInput.value = creditsToBuy;
  creditOutput.innerText = formatNumber(creditsToBuy);

  if (totalOutput) totalOutput.innerText = formatRupees(totalPayable);
  if (subtotalOutput) subtotalOutput.innerText = formatRupees(totalPayable);
  if (checkoutCreditOutput) checkoutCreditOutput.innerText = formatCreditLabel(creditsToBuy);
  if (projectedBalanceOutput) projectedBalanceOutput.innerText = formatNumber(projectedBalance);
}

async function createRazorpayOrder(creditsToBuy, totalPayable){
  if (!razorpayConfig.orderEndpoint) return null;

  const response = await fetch(razorpayConfig.orderEndpoint, {
    method:'POST',
    headers:{ 
      'Content-Type':'application/json',
      'X-CSRF-Token': window.csrfToken || ""
    },
    body:JSON.stringify({
      credits:creditsToBuy,
      amount:totalPayable,
      currency:'INR'
    })
  });

  if (!response.ok) {
    throw new Error('Could not create a Razorpay order.');
  }

  return response.json();
}

async function openRazorpayCheckout(){
  if (!creditInput) return;

  updatePurchaseEstimator();

  if (!window.Razorpay) {
    showPaymentStatus('Razorpay Checkout did not load. Check your internet connection and try again.', 'error');
    return;
  }

  if (!razorpayConfig.keyId || razorpayConfig.keyId.includes('REPLACE_WITH_KEY_ID')) {
    showPaymentStatus('Add your Razorpay Key ID in js/buy.js before accepting payments.', 'error');
    return;
  }

  const creditsToBuy = getCreditsToBuy();
  const totalPayable = creditsToBuy * pricePerCredit;
  const options = {
    key:razorpayConfig.keyId,
    amount:totalPayable * 100,
    currency:'INR',
    name:razorpayConfig.businessName,
    description:`${formatCreditLabel(creditsToBuy)} purchase`,
    notes:{
      credits:String(creditsToBuy)
    },
    theme:{
      color:'#FF3131'
    },
    handler(response){
      showPaymentStatus(`Payment successful. Payment ID: ${response.razorpay_payment_id}`, 'success');
    },
    modal:{
      ondismiss(){
        showPaymentStatus('Payment was closed before completion.');
      }
    }
  };

  try {
    showPaymentStatus('Opening secure Razorpay checkout...');
    const order = await createRazorpayOrder(creditsToBuy, totalPayable);

    if (order && order.id) {
      options.order_id = order.id;
    }

    const checkout = new Razorpay(options);
    checkout.on('payment.failed', response => {
      const reason = response.error && response.error.description ? response.error.description : 'Payment failed. Please try again.';
      showPaymentStatus(reason, 'error');
    });
    checkout.open();
  } catch (error) {
    showPaymentStatus(error.message || 'Could not start payment. Please try again.', 'error');
  }
}

if (creditInput) {
  creditInput.addEventListener('input', updatePurchaseEstimator);

  document.querySelectorAll('.quick-amount').forEach(button => {
    button.addEventListener('click', () => {
      creditInput.value = button.dataset.credits;
      updatePurchaseEstimator();
    });
  });

  updatePurchaseEstimator();
}

if (buyCreditsButton) {
  buyCreditsButton.addEventListener('click', openRazorpayCheckout);
}
