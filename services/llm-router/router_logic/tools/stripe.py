from langchain_core.tools import tool
from loguru import logger
import stripe
from router_logic.config import settings

@tool
def process_stripe_refund(order_id: str, amount: float, reason: str = "requested_by_customer") -> str:
    """
    Process a real financial refund in Stripe for the specified Order ID and Amount.
    Use this if the user wants to 'get my money back' or 'cancel and refund'.
    """
    logger.info(f"💳 [STRIPE TOOL] Live Refund Strike: Order {order_id} | Amount ${amount}")
    
    api_key = settings.STRIPE_SECRET_KEY
    if api_key == "sk_test_mock" or not api_key:
        logger.warning("⚠️ [STRIPE TOOL] Stripe Secret Key missing. Falling back to Sandbox Mode.")
        return f"Stripe Result (Sandbox): Refund of ${amount} for order '{order_id}' was successful. RefundID: re_mock_123. [Note: Add STRIPE_SECRET_KEY to .env for real strikes]"

    stripe.api_key = api_key
    
    try:
        # In a real Stripe integration, you usually refund a CHARGE_ID or PAYMENT_INTENT_ID
        # Here we assume the order_id is the charge ID for the purpose of the tool
        refund = stripe.Refund.create(
            charge=order_id,
            amount=int(amount * 100), # Stripe uses cents
            reason=reason
        )
        logger.info(f"✅ [STRIPE TOOL] Refund successful: {refund.id}")
        return f"Stripe Result: Successfully processed a refund of ${amount}. Refund ID: {refund.id}."

    except stripe.error.StripeError as e:
        logger.error(f"❌ [STRIPE TOOL] Stripe Error: {e.user_message}")
        return f"Error: Stripe transaction failed: {e.user_message}"
    except Exception as e:
        logger.error(f"❌ [STRIPE TOOL] Unexpected error: {e}")
        return f"Error: An unexpected error occurred: {str(e)}"

@tool
def check_refund_status(refund_id: str) -> str:
    """Check the status of a previously issued Stripe refund."""
    logger.info(f"💳 [STRIPE TOOL] Checking Status: {refund_id}")
    
    api_key = settings.STRIPE_SECRET_KEY
    if api_key == "sk_test_mock" or not api_key:
        return f"Stripe Result (Sandbox): Refund '{refund_id}' is currently 'succeeded'."

    stripe.api_key = api_key
    try:
        refund = stripe.Refund.retrieve(refund_id)
        return f"Stripe Result: Refund status for '{refund_id}' is '{refund.status}'."
    except Exception as e:
        return f"Error: Could not retrieve refund status: {str(e)}"

@tool
def generate_checkout_link(product_id: str, quantity: int = 1) -> str:
    """
    Generate a real secure payment checkout link for a specific product.
    Use this when the user says 'I want to buy', 'checkout', or 'pay now'.
    """
    logger.info(f"💳 [STRIPE TOOL] Live Checkout Generation: Product {product_id}")
    
    api_key = settings.STRIPE_SECRET_KEY
    if api_key == "sk_test_mock" or not api_key:
        return "I have generated a secure checkout link for you. [BUY_BUTTON: https://checkout.stripe.com/pay/cs_test_mock_123]"

    stripe.api_key = api_key
    try:
        # Mocking the price ID as product_id for this implementation
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': product_id,
                'quantity': quantity,
            }],
            mode='payment',
            success_url='https://example.com/success',
            cancel_url='https://example.com/cancel',
        )
        return f"I have generated a secure checkout link for you. [BUY_BUTTON: {session.url}]"
    except Exception as e:
        return f"Error: Failed to generate checkout link: {str(e)}"
