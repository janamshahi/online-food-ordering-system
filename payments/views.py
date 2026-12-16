import base64
import binascii
import hashlib
import hmac
import json
import uuid
from decimal import Decimal, InvalidOperation

import requests

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.models import Customer
from cart.models import Cart
from invoices.models import Invoice
from notifications.models import Notification
from orders.models import Order

from .models import Payment


# =========================================================
# ESEWA HMAC-SHA256 SIGNATURE
# =========================================================

def generate_esewa_signature(message):
    """
    Generate eSewa HMAC-SHA256 Base64 signature.

    eSewa ePay V2:
        HMAC-SHA256
        Base64 encoded
    """

    secret_key = str(
        getattr(
            settings,
            "ESEWA_SECRET_KEY",
            ""
        )
    ).strip()

    if not secret_key:
        raise ValueError(
            "ESEWA_SECRET_KEY is not configured."
        )

    message = str(message)

    digest = hmac.new(
        secret_key.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256
    ).digest()

    return base64.b64encode(
        digest
    ).decode("utf-8")


# =========================================================
# FORMAT ESEWA AMOUNT
# =========================================================

def format_esewa_amount(amount):
    """
    Format amount consistently for eSewa.

    Examples:
        100.00 -> 100
        100.50 -> 100.5
        1250.00 -> 1250
    """

    decimal_amount = Decimal(
        str(amount)
    ).quantize(
        Decimal("0.01")
    )

    return format(
        decimal_amount,
        "f"
    ).rstrip("0").rstrip(".")


# =========================================================
# ESEWA PAYMENT SIGNATURE
# =========================================================

def generate_payment_signature(
    total_amount,
    transaction_uuid,
    product_code
):
    """
    Generate eSewa ePay V2 payment signature.

    Signed message must be:

        total_amount=...,transaction_uuid=...,product_code=...

    The order is important.
    """

    total_amount = str(
        total_amount
    ).strip()

    transaction_uuid = str(
        transaction_uuid
    ).strip()

    product_code = str(
        product_code
    ).strip()

    message = (
        f"total_amount={total_amount},"
        f"transaction_uuid={transaction_uuid},"
        f"product_code={product_code}"
    )

    return generate_esewa_signature(
        message
    )


# =========================================================
# VERIFY ESEWA RESPONSE SIGNATURE
# =========================================================

def verify_esewa_response(data):
    """
    Verify signed eSewa response.

    eSewa returns:
        signed_field_names
        signature

    We rebuild the message in exactly the same
    field order and verify the HMAC signature.
    """

    if not isinstance(data, dict):
        return False

    received_signature = data.get(
        "signature"
    )

    signed_field_names = data.get(
        "signed_field_names"
    )

    if not received_signature:
        return False

    if not signed_field_names:
        return False

    fields = [
        field.strip()
        for field in str(
            signed_field_names
        ).split(",")
        if field.strip()
    ]

    if not fields:
        return False

    message_parts = []

    for field in fields:

        if field not in data:
            return False

        message_parts.append(
            f"{field}={data[field]}"
        )

    message = ",".join(
        message_parts
    )

    try:

        expected_signature = (
            generate_esewa_signature(
                message
            )
        )

    except ValueError:

        return False

    return hmac.compare_digest(
        expected_signature,
        str(received_signature).strip()
    )


# =========================================================
# DECODE ESEWA RESPONSE
# =========================================================

def decode_esewa_response(encoded_data):
    """
    Decode eSewa Base64 response.
    """

    if not encoded_data:
        return None

    try:

        encoded_data = str(
            encoded_data
        ).strip()

        # Support URL-safe Base64 too.
        encoded_data = (
            encoded_data
            .replace("-", "+")
            .replace("_", "/")
        )

        missing_padding = (
            len(encoded_data) % 4
        )

        if missing_padding:
            encoded_data += "=" * (
                4 - missing_padding
            )

        decoded_bytes = base64.b64decode(
            encoded_data,
            validate=False
        )

        decoded_text = (
            decoded_bytes
            .decode("utf-8")
        )

        data = json.loads(
            decoded_text
        )

        if not isinstance(
            data,
            dict
        ):
            return None

        return data

    except (
        ValueError,
        TypeError,
        UnicodeDecodeError,
        json.JSONDecodeError,
        binascii.Error
    ):

        return None


# =========================================================
# GET CUSTOMER
# =========================================================

def get_customer(request):
    """
    Return logged-in normal customer.
    """

    return Customer.objects.filter(
        user=request.user,
        role="customer"
    ).first()


# =========================================================
# PAYMENT LIST
# RESTAURANT ADMIN
# =========================================================

@login_required(login_url="login")
def payment_list(request):

    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:

        messages.error(
            request,
            "You are not authorized to access payments."
        )

        return redirect("home")

    payments = (
        Payment.objects
        .select_related(
            "order",
            "order__customer",
            "order__customer__user",
        )
        .order_by("-payment_date")
    )

    context = {

        "payments": payments,

        "total_payments": payments.count(),

        "paid_payments": payments.filter(
            payment_status="Paid"
        ).count(),

        "pending_payments": payments.filter(
            payment_status="Pending"
        ).count(),

        "failed_payments": payments.filter(
            payment_status="Failed"
        ).count(),
    }

    return render(
        request,
        "payments/payment_list.html",
        context
    )


# =========================================================
# PAYMENT DETAIL
# RESTAURANT ADMIN
# =========================================================

@login_required(login_url="login")
def payment_detail(
    request,
    payment_id
):

    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:

        messages.error(
            request,
            "You are not authorized to access payment details."
        )

        return redirect("home")

    payment = get_object_or_404(
        Payment.objects.select_related(
            "order",
            "order__customer",
            "order__customer__user",
        ),
        id=payment_id
    )

    return render(
        request,
        "payments/payment_detail.html",
        {
            "payment": payment
        }
    )


# =========================================================
# MANUAL PAYMENT STATUS UPDATE
# RESTAURANT ADMIN
# =========================================================

@login_required(login_url="login")
def update_payment_status(
    request,
    payment_id
):

    customer = Customer.objects.filter(
        user=request.user,
        role="admin"
    ).first()

    if not customer:

        messages.error(
            request,
            "You are not authorized to update payments."
        )

        return redirect("home")

    if request.method != "POST":

        return redirect(
            "payment_detail",
            payment_id=payment_id
        )

    payment = get_object_or_404(
        Payment.objects.select_related(
            "order",
            "order__customer",
        ),
        id=payment_id
    )

    new_status = (
        request.POST.get(
            "payment_status"
        ) or ""
    ).strip()

    allowed_statuses = {
        "Pending",
        "Paid",
        "Failed",
        "Refunded",
    }

    if new_status not in allowed_statuses:

        messages.error(
            request,
            "Invalid payment status."
        )

        return redirect(
            "payment_detail",
            payment_id=payment.id
        )

    with transaction.atomic():

        payment = (
            Payment.objects
            .select_for_update()
            .select_related(
                "order",
                "order__customer",
            )
            .get(
                id=payment.id
            )
        )

        order = payment.order

        old_status = payment.payment_status

        payment.payment_status = new_status

        payment.save(
            update_fields=[
                "payment_status",
                "updated_at",
            ]
        )

        # -------------------------------------------------
        # PAID
        # -------------------------------------------------

        if new_status == "Paid":

            order.payment_status = "Paid"

            if order.order_status not in [
                "Cancelled",
                "Delivered",
            ]:

                order.order_status = "Pending"

            order.save(
                update_fields=[
                    "payment_status",
                    "order_status",
                ]
            )

            Invoice.objects.get_or_create(
                order=order,
                defaults={
                    "invoice_number":
                        f"INV-{order.id:06d}"
                }
            )

            if old_status != "Paid":

                Notification.objects.create(
                    customer=order.customer,
                    order=order,
                    title=(
                        f"Payment Successful - "
                        f"Order #{order.id}"
                    ),
                    message=(
                        f"Your payment for order "
                        f"#{order.id} has been confirmed "
                        f"by the restaurant."
                    ),
                    notification_type="order",
                    is_read=False,
                )

        # -------------------------------------------------
        # FAILED
        # -------------------------------------------------

        elif new_status == "Failed":

            order.payment_status = "Failed"

            order.save(
                update_fields=[
                    "payment_status"
                ]
            )

        # -------------------------------------------------
        # PENDING
        # -------------------------------------------------

        elif new_status == "Pending":

            order.payment_status = "Pending"

            order.save(
                update_fields=[
                    "payment_status"
                ]
            )

        # -------------------------------------------------
        # REFUNDED
        # -------------------------------------------------

        elif new_status == "Refunded":

            order.payment_status = "Refunded"

            order.save(
                update_fields=[
                    "payment_status"
                ]
            )

    if old_status == new_status:

        messages.info(
            request,
            (
                f"Payment #{payment.id} is already "
                f"marked as {new_status}."
            )
        )

    else:

        messages.success(
            request,
            (
                f"Payment #{payment.id} status changed "
                f"from {old_status} to {new_status}."
            )
        )

    return redirect(
        "payment_detail",
        payment_id=payment.id
    )


# =========================================================
# ESEWA PAYMENT
# =========================================================

@login_required(login_url="login")
def esewa_payment(
    request,
    order_id
):

    # -----------------------------------------------------
    # ONLY CUSTOMER
    # -----------------------------------------------------

    customer = get_customer(
        request
    )

    if not customer:

        messages.error(
            request,
            "Only customers can make online payments."
        )

        return redirect("home")

    # -----------------------------------------------------
    # GET ORDER
    # -----------------------------------------------------

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=customer,
        payment_method="ONLINE"
    )

    # -----------------------------------------------------
    # GET PAYMENT
    # -----------------------------------------------------

    payment = get_object_or_404(
        Payment,
        order=order,
        payment_method="ONLINE"
    )

    # -----------------------------------------------------
    # ALREADY PAID
    # -----------------------------------------------------

    if (
        payment.payment_status == "Paid"
        or
        order.payment_status == "Paid"
    ):

        messages.info(
            request,
            f"Order #{order.id} has already been paid."
        )

        return redirect(
            "order_success",
            order_id=order.id
        )

    # -----------------------------------------------------
    # CANCELLED
    # -----------------------------------------------------

    if order.order_status == "Cancelled":

        messages.error(
            request,
            "This order has already been cancelled."
        )

        return redirect(
            "my_orders"
        )

    # =====================================================
    # ESEWA CONFIGURATION
    # =====================================================

    product_code = str(
        getattr(
            settings,
            "ESEWA_PRODUCT_CODE",
            ""
        )
    ).strip()

    payment_url = str(
        getattr(
            settings,
            "ESEWA_PAYMENT_URL",
            ""
        )
    ).strip()

    secret_key = str(
        getattr(
            settings,
            "ESEWA_SECRET_KEY",
            ""
        )
    ).strip()

    # -----------------------------------------------------
    # CONFIGURATION CHECK
    # -----------------------------------------------------

    if not product_code:

        messages.error(
            request,
            "eSewa product code is not configured."
        )

        return redirect(
            "checkout"
        )

    if not payment_url:

        messages.error(
            request,
            "eSewa payment URL is not configured."
        )

        return redirect(
            "checkout"
        )

    if not secret_key:

        messages.error(
            request,
            "eSewa secret key is not configured."
        )

        return redirect(
            "checkout"
        )

    # =====================================================
    # ORDER AMOUNT
    # =====================================================

    try:

        amount = Decimal(
            str(order.total_price)
        )

    except (
        ValueError,
        TypeError,
        InvalidOperation
    ):

        messages.error(
            request,
            "Invalid order amount."
        )

        return redirect(
            "checkout"
        )

    if amount <= Decimal("0.00"):

        messages.error(
            request,
            "Invalid payment amount."
        )

        return redirect(
            "checkout"
        )

    # =====================================================
    # NORMALIZE AMOUNT
    # =====================================================

    formatted_amount = format_esewa_amount(
        amount
    )

    # =====================================================
    # TRANSACTION UUID
    # =====================================================

    if (
        not payment.transaction_uuid
        or
        payment.payment_status == "Failed"
    ):

        transaction_uuid = (
            f"ORDER-{order.id}-"
            f"{uuid.uuid4().hex}"
        )

        payment.transaction_uuid = (
            transaction_uuid
        )

        payment.product_code = (
            product_code
        )

        payment.payment_status = (
            "Pending"
        )

        payment.save(
            update_fields=[
                "transaction_uuid",
                "product_code",
                "payment_status",
                "updated_at",
            ]
        )

        if order.payment_status == "Failed":

            order.payment_status = "Pending"

            order.save(
                update_fields=[
                    "payment_status"
                ]
            )

    else:

        transaction_uuid = str(
            payment.transaction_uuid
        ).strip()

        if payment.product_code != product_code:

            payment.product_code = (
                product_code
            )

            payment.save(
                update_fields=[
                    "product_code",
                    "updated_at",
                ]
            )

    # =====================================================
    # SIGNED FIELD NAMES
    # =====================================================

    signed_field_names = (
        "total_amount,"
        "transaction_uuid,"
        "product_code"
    )

    # =====================================================
    # SIGNATURE
    # =====================================================

    signature = generate_payment_signature(
        total_amount=formatted_amount,
        transaction_uuid=transaction_uuid,
        product_code=product_code
    )

    # =====================================================
    # CALLBACK URLS
    # =====================================================

    success_url = request.build_absolute_uri(
        reverse(
            "esewa_success"
        )
    )

    failure_url = request.build_absolute_uri(
        reverse(
            "esewa_failure"
        )
    )

    # =====================================================
    # PAYMENT DATA
    # =====================================================

    payment_data = {

        "amount":
            formatted_amount,

        "tax_amount":
            "0",

        "total_amount":
            formatted_amount,

        "transaction_uuid":
            transaction_uuid,

        "product_code":
            product_code,

        "product_service_charge":
            "0",

        "product_delivery_charge":
            "0",

        "success_url":
            success_url,

        "failure_url":
            failure_url,

        "signed_field_names":
            signed_field_names,

        "signature":
            signature,
    }

    # =====================================================
    # DEBUG
    # =====================================================

    signed_message = (
        f"total_amount={formatted_amount},"
        f"transaction_uuid={transaction_uuid},"
        f"product_code={product_code}"
    )

    print()
    print("=" * 75)
    print("ESEWA PAYMENT REQUEST")
    print("=" * 75)
    print("ORDER ID:")
    print(order.id)
    print()
    print("AMOUNT:")
    print(formatted_amount)
    print()
    print("TRANSACTION UUID:")
    print(transaction_uuid)
    print()
    print("PRODUCT CODE:")
    print(product_code)
    print()
    print("SIGNED FIELD NAMES:")
    print(signed_field_names)
    print()
    print("SIGNED MESSAGE:")
    print(signed_message)
    print()
    print("SIGNATURE:")
    print(signature)
    print()
    print("PAYMENT URL:")
    print(payment_url)
    print("=" * 75)
    print()

    # =====================================================
    # RENDER
    # =====================================================

    return render(
        request,
        "payments/esewa_payment.html",
        {
            "payment_url":
                payment_url,

            "payment_data":
                payment_data,

            "order":
                order,
        }
    )


# =========================================================
# ESEWA SUCCESS
# =========================================================

@login_required(login_url="login")
def esewa_success(request):

    encoded_data = request.GET.get(
        "data"
    )

    if not encoded_data:

        messages.error(
            request,
            "Invalid eSewa payment response."
        )

        return redirect(
            "my_orders"
        )

    data = decode_esewa_response(
        encoded_data
    )

    if not data:

        messages.error(
            request,
            "Unable to read the eSewa payment response."
        )

        return redirect(
            "my_orders"
        )

    # =====================================================
    # VERIFY RESPONSE SIGNATURE
    # =====================================================

    if not verify_esewa_response(
        data
    ):

        messages.error(
            request,
            "Payment verification failed."
        )

        return redirect(
            "my_orders"
        )

    # =====================================================
    # RESPONSE VALUES
    # =====================================================

    transaction_uuid = data.get(
        "transaction_uuid"
    )

    product_code = data.get(
        "product_code"
    )

    status = data.get(
        "status"
    )

    transaction_code = data.get(
        "transaction_code"
    )

    total_amount = data.get(
        "total_amount"
    )

    # =====================================================
    # BASIC VALIDATION
    # =====================================================

    if not transaction_uuid:

        messages.error(
            request,
            "Invalid transaction."
        )

        return redirect(
            "my_orders"
        )

    if not product_code:

        messages.error(
            request,
            "Invalid eSewa product code."
        )

        return redirect(
            "my_orders"
        )

    # =====================================================
    # FIND PAYMENT
    # =====================================================

    payment = (
        Payment.objects
        .select_related(
            "order",
            "order__customer",
            "order__customer__user",
        )
        .filter(
            transaction_uuid=transaction_uuid,
            payment_method="ONLINE"
        )
        .first()
    )

    if not payment:

        messages.error(
            request,
            "Payment record was not found."
        )

        return redirect(
            "my_orders"
        )

    # =====================================================
    # USER SECURITY
    # =====================================================

    if (
        payment.order.customer.user
        != request.user
    ):

        messages.error(
            request,
            "You are not authorized to access this payment."
        )

        return redirect(
            "home"
        )

    order = payment.order

    # =====================================================
    # PRODUCT CODE CHECK
    # =====================================================

    expected_product_code = str(
        getattr(
            settings,
            "ESEWA_PRODUCT_CODE",
            ""
        )
    ).strip()

    if (
        str(product_code).strip()
        != expected_product_code
    ):

        messages.error(
            request,
            "Invalid payment product code."
        )

        return redirect(
            "my_orders"
        )

    # =====================================================
    # AMOUNT CHECK
    # =====================================================

    try:

        returned_amount = Decimal(
            str(total_amount)
        )

        expected_amount = Decimal(
            str(order.total_price)
        )

    except (
        ValueError,
        TypeError,
        InvalidOperation
    ):

        messages.error(
            request,
            "Invalid payment amount."
        )

        return redirect(
            "my_orders"
        )

    if returned_amount != expected_amount:

        messages.error(
            request,
            "Payment amount does not match the order."
        )

        return redirect(
            "my_orders"
        )

    # =====================================================
    # ESEWA STATUS
    # =====================================================

    if status != "COMPLETE":

        messages.warning(
            request,
            (
                "eSewa has not confirmed this "
                "payment as complete."
            )
        )

        return redirect(
            "esewa_payment",
            order_id=order.id
        )

    # =====================================================
    # SERVER-SIDE STATUS VERIFICATION
    # =====================================================

    status_url = str(
        getattr(
            settings,
            "ESEWA_STATUS_URL",
            ""
        )
    ).strip()

    if not status_url:

        messages.error(
            request,
            "eSewa status URL is not configured."
        )

        return redirect(
            "esewa_payment",
            order_id=order.id
        )

    try:

        verification_response = requests.get(
            status_url,
            params={
                "product_code":
                    expected_product_code,

                "total_amount":
                    format_esewa_amount(
                        expected_amount
                    ),

                "transaction_uuid":
                    transaction_uuid,
            },
            timeout=15
        )

        verification_response.raise_for_status()

        verification_data = (
            verification_response.json()
        )

    except (
        requests.RequestException,
        ValueError,
        json.JSONDecodeError
    ):

        messages.error(
            request,
            (
                "Unable to verify the payment "
                "with eSewa. Please try again."
            )
        )

        return redirect(
            "esewa_payment",
            order_id=order.id
        )

    # =====================================================
    # VERIFY SERVER STATUS
    # =====================================================

    verified_status = (
        verification_data.get(
            "status"
        )
    )

    if verified_status != "COMPLETE":

        messages.error(
            request,
            "eSewa could not confirm the payment."
        )

        return redirect(
            "esewa_payment",
            order_id=order.id
        )

    # =====================================================
    # VERIFY PRODUCT CODE
    # =====================================================

    verified_product_code = (
        verification_data.get(
            "scd"
        )
        or
        verification_data.get(
            "product_code"
        )
    )

    if (
        verified_product_code
        and
        str(
            verified_product_code
        ).strip()
        != expected_product_code
    ):

        messages.error(
            request,
            (
                "eSewa verification returned "
                "an invalid product code."
            )
        )

        return redirect(
            "esewa_payment",
            order_id=order.id
        )

    # =====================================================
    # VERIFY TRANSACTION UUID
    # =====================================================

    verified_transaction_uuid = (
        verification_data.get(
            "transaction_uuid"
        )
    )

    if (
        verified_transaction_uuid
        and
        str(
            verified_transaction_uuid
        ).strip()
        != transaction_uuid
    ):

        messages.error(
            request,
            "eSewa transaction verification failed."
        )

        return redirect(
            "esewa_payment",
            order_id=order.id
        )

    # =====================================================
    # VERIFY AMOUNT
    # =====================================================

    verified_total_amount = (
        verification_data.get(
            "totalAmount"
        )
    )

    if verified_total_amount is None:

        verified_total_amount = (
            verification_data.get(
                "total_amount"
            )
        )

    if verified_total_amount is not None:

        try:

            verified_amount = Decimal(
                str(
                    verified_total_amount
                )
            )

        except (
            ValueError,
            TypeError,
            InvalidOperation
        ):

            messages.error(
                request,
                "Invalid amount returned by eSewa."
            )

            return redirect(
                "esewa_payment",
                order_id=order.id
            )

        if verified_amount != expected_amount:

            messages.error(
                request,
                (
                    "The verified eSewa amount "
                    "does not match the order amount."
                )
            )

            return redirect(
                "esewa_payment",
                order_id=order.id
            )

    # =====================================================
    # TRANSACTION REFERENCE
    # =====================================================

    reference_id = (
        transaction_code
        or
        verification_data.get(
            "refId"
        )
        or
        verification_data.get(
            "ref_id"
        )
        or
        verification_data.get(
            "pid"
        )
    )

    # =====================================================
    # FINAL DATABASE UPDATE
    # =====================================================

    with transaction.atomic():

        payment = (
            Payment.objects
            .select_for_update()
            .select_related(
                "order",
                "order__customer",
            )
            .get(
                id=payment.id
            )
        )

        order = payment.order

        # -------------------------------------------------
        # PREVENT DUPLICATE PROCESSING
        # -------------------------------------------------

        if payment.payment_status != "Paid":

            payment.payment_status = "Paid"

            payment.transaction_id = (
                reference_id
            )

            payment.product_code = (
                expected_product_code
            )

            payment.save(
                update_fields=[
                    "payment_status",
                    "transaction_id",
                    "product_code",
                    "updated_at",
                ]
            )

            order.payment_status = "Paid"

            if order.order_status != "Cancelled":

                order.order_status = "Pending"

            order.save(
                update_fields=[
                    "payment_status",
                    "order_status",
                ]
            )

            # -------------------------------------------------
            # CREATE INVOICE
            # -------------------------------------------------

            Invoice.objects.get_or_create(
                order=order,
                defaults={
                    "invoice_number":
                        f"INV-{order.id:06d}"
                }
            )

            # -------------------------------------------------
            # NOTIFICATION
            # -------------------------------------------------

            Notification.objects.create(
                customer=order.customer,
                order=order,
                title=(
                    f"Payment Successful - "
                    f"Order #{order.id}"
                ),
                message=(
                    f"Your online payment for order "
                    f"#{order.id} was successful. "
                    f"Your order has been received."
                ),
                notification_type="order",
                is_read=False,
            )

            # -------------------------------------------------
            # CLEAR CUSTOMER CART
            # -------------------------------------------------

            Cart.objects.filter(
                customer=order.customer
            ).delete()

    # =====================================================
    # SUCCESS
    # =====================================================

    messages.success(
        request,
        f"Payment successful for Order #{order.id}."
    )

    return redirect(
        "order_success",
        order_id=order.id
    )


# =========================================================
# FORMAT STATUS AMOUNT
# =========================================================

def formatted_amount_for_status(
    amount
):
    """
    Format total amount for eSewa status API.
    """

    return format_esewa_amount(
        amount
    )


# =========================================================
# ESEWA FAILURE
# =========================================================

@login_required(login_url="login")
def esewa_failure(request):

    transaction_uuid = request.GET.get(
        "transaction_uuid"
    )

    encoded_data = request.GET.get(
        "data"
    )

    decoded_data = None

    if encoded_data:

        decoded_data = (
            decode_esewa_response(
                encoded_data
            )
        )

        if decoded_data:

            transaction_uuid = (
                decoded_data.get(
                    "transaction_uuid"
                )
                or
                transaction_uuid
            )

    # =====================================================
    # FIND PAYMENT
    # =====================================================

    if transaction_uuid:

        payment = (
            Payment.objects
            .select_related(
                "order",
                "order__customer",
            )
            .filter(
                transaction_uuid=transaction_uuid,
                payment_method="ONLINE"
            )
            .first()
        )

        if payment:

            if (
                payment.order.customer.user
                == request.user
            ):

                if payment.payment_status != "Paid":

                    with transaction.atomic():

                        payment = (
                            Payment.objects
                            .select_for_update()
                            .select_related(
                                "order"
                            )
                            .get(
                                id=payment.id
                            )
                        )

                        if (
                            payment.payment_status
                            != "Paid"
                        ):

                            payment.payment_status = (
                                "Failed"
                            )

                            payment.save(
                                update_fields=[
                                    "payment_status",
                                    "updated_at",
                                ]
                            )

                            payment.order.payment_status = (
                                "Failed"
                            )

                            payment.order.save(
                                update_fields=[
                                    "payment_status"
                                ]
                            )

    # =====================================================
    # FAILURE PAGE
    # =====================================================

    return render(
        request,
        "payments/esewa_failure.html"
    )