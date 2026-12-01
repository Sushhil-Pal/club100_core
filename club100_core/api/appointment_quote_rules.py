"""Pure appointment quote math. No financial posting authorization."""
from decimal import Decimal, ROUND_HALF_UP
from club100_core.accounting.promotion_rules import rupees
from club100_core.accounting.hybrid_gst import normalized_rate


def tender_quote(price, backed_balance, wallet_requested, tax_rate):
    gross, balance, wallet = map(rupees, (price, backed_balance, wallet_requested))
    if gross <= 0 or wallet > min(balance, gross):
        raise ValueError('Wallet tender exceeds available backed balance or price.')
    gateway = gross - wallet
    if 0 < gateway < Decimal('1.00'):
        raise ValueError('Gateway tender must be at least INR 1.00.')
    rate = normalized_rate(tax_rate)
    net = (gross / (1 + rate / 100)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return dict(amountPayable=str(gross), walletApplied=str(wallet), gatewayDue=str(gateway),
                backedWalletBalance=str(balance), gstPercent=str(rate), netAmount=str(net),
                taxAmount=str(gross-net), currency='INR')
