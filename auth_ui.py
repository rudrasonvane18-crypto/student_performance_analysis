"""Landing page and login / sign-up screens: phone OTP, Google, email."""
import re

import streamlit as st

import coaching

CSS = """<style>
.block-container{max-width:1050px;padding-top:2rem}
.hero{background:linear-gradient(135deg,#4f46e5,#7c3aed);color:#fff;border-radius:24px;padding:3.5rem 2rem;text-align:center;margin:1rem 0 1.2rem}
.hero h1{color:#fff;font-size:2.5rem;line-height:1.2;margin:0 0 .8rem;padding:0}
.hero p{font-size:1.1rem;opacity:.92;margin:0}
.feat{border:1px solid rgba(128,128,128,.3);border-radius:16px;padding:1.2rem;height:100%}
.brand{font-size:1.25rem;font-weight:700;padding-top:.4rem}
.stButton>button{border-radius:12px;min-height:3rem;font-weight:600}
</style>"""


def _go(step):
    st.session_state.auth_step = step


def _setting(key, default=None):
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


def _send_otp(phone, code):
    """Twilio SMS if [sms] is in secrets; otherwise show the code on screen only when DEV_OTP = true."""
    sms = _setting("sms")
    if sms:
        from twilio.rest import Client
        Client(sms["account_sid"], sms["auth_token"]).messages.create(
            to=phone, from_=sms["from_number"], body=f"Aapka Student Analysis OTP: {code}. 10 minute mein expire hoga.")
    elif _setting("DEV_OTP"):
        st.session_state.dev_otp = code
    else:
        raise RuntimeError("SMS service set up nahi hai.")


def _issue_otp(phone, resend=False):
    """Send a new OTP. False (with an error shown) if it could not be sent."""
    code = coaching.start_otp(phone)
    if code is None:
        if resend:
            st.warning("OTP abhi bheja gaya hai. 30 second baad dobara try karein.")
            return False
        return True  # abhi bheja gaya OTP hi chalega
    try:
        _send_otp(phone, code)
    except Exception:
        coaching.cancel_otp(phone)
        st.error("OTP nahi bheja ja saka. SMS service set up nahi hai ya setting galat hai.")
        return False
    return True


def _back(step):
    st.button("Back", icon=":material/arrow_back:", on_click=_go, args=(step,))


def _landing():
    brand, login = st.columns([4, 1])
    brand.markdown('<div class="brand">:material/school: Student Analysis</div>', unsafe_allow_html=True)
    login.button("Log in", width="stretch", on_click=_go, args=("options",))
    st.markdown(
        '<div class="hero"><h1>Apne coaching ke students ki performance samjhein</h1>'
        "<p>Students add karein, risk pehchanein aur AI assistant se seedha sawal poochein.</p></div>",
        unsafe_allow_html=True)
    _, mid, _ = st.columns([1.5, 1, 1.5])
    mid.button("Sign up free", type="primary", width="stretch", on_click=_go, args=("options",))
    cards = [("Private data", "Har institute ka data alag rehta hai. Dusra institute use nahi dekh sakta."),
             ("Analysis", "Batch-wise average, attendance aur risk level ek nazar mein."),
             ("AI assistant", "Pooochein: kin students par pehle dhyan dena hai?")]
    for col, (title, text) in zip(st.columns(3), cards):
        col.markdown(f'<div class="feat"><b>{title}</b><br>{text}</div>', unsafe_allow_html=True)


def _options():
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid, st.container(border=True):
        st.markdown("### Log in or sign up in seconds")
        st.caption("Naya account apne aap ban jayega.")
        st.button("Continue with phone number", icon=":material/smartphone:", width="stretch",
                  on_click=_go, args=("phone",))
        if st.button("Continue with Google", icon=":material/account_circle:", width="stretch"):
            if _setting("auth"):
                st.login()
            else:
                st.info("Google login abhi set up nahi hai.")
        st.button("Continue with email", icon=":material/mail:", width="stretch", on_click=_go, args=("email",))
        st.caption("Aapke students ka data sirf aapke institute ko dikhta hai.")
    _back(None)


def _email():
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid, st.container(border=True):
        sign_in, sign_up = st.tabs(["Log in", "Sign up"])
        with sign_in, st.form("login"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Log in", type="primary", width="stretch"):
                user = coaching.login(email, password)
                if user:
                    st.session_state.institute = user
                    st.rerun()
                st.error("Login nahi hua. 5 galat koshish par 5 minute ka lock lagta hai.")
        with sign_up, st.form("register"):
            name = st.text_input("Coaching institute ka naam")
            new_email = st.text_input("Email", key="reg_email")
            password = st.text_input("Password (kam se kam 8 characters)", type="password", key="reg_pw")
            if st.form_submit_button("Account banayein", type="primary", width="stretch"):
                try:
                    coaching.register(name, new_email, password)
                    st.success("Account ban gaya. Ab Log in tab se login karein.")
                except ValueError as e:
                    st.error(str(e))
    _back("options")


def _phone():
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid, st.container(border=True), st.form("phone"):
        st.markdown("### Enter your mobile number")
        st.caption("Hum aapko 6 digit ka OTP bhejenge.")
        code_col, num_col = st.columns([1, 4])
        code_col.text_input("Code", "+91", disabled=True)
        number = num_col.text_input("Mobile number", max_chars=10, placeholder="10 digit number")
        if st.form_submit_button("Send OTP", type="primary", width="stretch"):
            if not re.fullmatch(r"[6-9]\d{9}", number):
                st.error("Sahi 10 digit ka mobile number daalein.")
            else:
                phone = "+91" + number
                if _issue_otp(phone):
                    st.session_state.phone_number = phone
                    _go("otp")
                    st.rerun()
    _back("options")


def _otp():
    phone = st.session_state.get("phone_number")
    if not phone:
        return _go("phone") or st.rerun()
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid, st.container(border=True):
        st.markdown("### Enter the OTP")
        st.caption(f"6 digit ka code {phone[:3]} {'*' * 6}{phone[-4:]} par bheja gaya hai.")
        if "dev_otp" in st.session_state:
            st.info(f"Testing mode. OTP: {st.session_state.dev_otp}")
        with st.form("otp"):
            code = st.text_input("OTP", max_chars=6)
            if st.form_submit_button("Verify", type="primary", width="stretch"):
                if coaching.check_otp(phone, code):
                    user = coaching.phone_login(phone)
                    if user is None:
                        st.error("Is number ka account nahi khul sakta.")
                    else:
                        st.session_state.pop("dev_otp", None)
                        if user[2]:
                            st.session_state.pending = user[0]
                            _go("name")
                        else:
                            st.session_state.institute = user[:2]
                        st.rerun()
                else:
                    st.error("OTP galat ya expire ho gaya hai.")
        if st.button("Resend OTP"):
            if _issue_otp(phone, resend=True):
                st.rerun()
    _back("phone")


def _name():
    iid = st.session_state.get("pending")
    if not iid:
        return _go("options") or st.rerun()
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid, st.container(border=True), st.form("name"):
        st.markdown("### Apne institute ka naam likhein")
        name = st.text_input("Coaching institute ka naam")
        if st.form_submit_button("Continue", type="primary", width="stretch") and name.strip():
            coaching.rename(iid, name.strip())
            st.session_state.institute = (iid, name.strip())
            st.session_state.pop("pending")
            st.rerun()


def show():
    st.markdown(CSS, unsafe_allow_html=True)
    if st.user.get("is_logged_in"):
        st.error("Is Google account se login nahi ho sakta. Agar is email par password wala account hai, to email se login karein.")
        return st.button("Wapas jaayein", on_click=st.logout)
    screens = {None: _landing, "options": _options, "email": _email, "phone": _phone, "otp": _otp, "name": _name}
    screens[st.session_state.get("auth_step")]()
