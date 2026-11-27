
def send_sms(phone, otp):
    """
    Development-only SMS backend.
    Prints OTP in the Django terminal instead of sending a real SMS.
    """

    print("\n================================")
    print("       TEST OTP MESSAGE")
    print("================================")
    print(f"Phone Number: {phone}")
    print(f"Your OTP is: {otp}")
    print("================================\n")

    return True
