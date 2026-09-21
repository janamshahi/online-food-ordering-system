from django.urls import path

from . import views


urlpatterns = [

    # =====================================================
    # PAYMENT LIST
    # RESTAURANT ADMIN
    # =====================================================

    path(
        "",
        views.payment_list,
        name="payments"
    ),

    # =====================================================
    # PAYMENT DETAIL
    # RESTAURANT ADMIN
    # =====================================================

    path(
        "<int:payment_id>/",
        views.payment_detail,
        name="payment_detail"
    ),

    # =====================================================
    # MANUAL PAYMENT STATUS UPDATE
    # RESTAURANT ADMIN
    # =====================================================

    path(
        "<int:payment_id>/update-status/",
        views.update_payment_status,
        name="update_payment_status"
    ),

    # =====================================================
    # ESEWA PAYMENT
    # =====================================================

    path(
        "esewa/<int:order_id>/",
        views.esewa_payment,
        name="esewa_payment"
    ),

    # =====================================================
    # ESEWA SUCCESS
    # =====================================================

    path(
        "esewa/success/",
        views.esewa_success,
        name="esewa_success"
    ),

    # =====================================================
    # ESEWA FAILURE
    # =====================================================

    path(
        "esewa/failure/",
        views.esewa_failure,
        name="esewa_failure"
    ),

]
