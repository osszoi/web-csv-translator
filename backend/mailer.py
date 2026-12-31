import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def send_ready_email(to_email: str, download_url: str) -> None:
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    smtp_from = os.getenv("SMTP_FROM", smtp_user)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Your translated CSV is ready"
    msg["From"] = smtp_from
    msg["To"] = to_email

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0;padding:0;background:#0d0d1a;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#0d0d1a;padding:48px 16px;">
    <tr>
      <td align="center">
        <table width="520" cellpadding="0" cellspacing="0" style="max-width:520px;width:100%;">

          <!-- logo row -->
          <tr>
            <td style="padding-bottom:32px;text-align:center;">
              <span style="color:#6366f1;font-size:13px;font-weight:700;letter-spacing:2px;text-transform:uppercase;">CSV Translator</span>
            </td>
          </tr>

          <!-- card -->
          <tr>
            <td style="background:#ffffff;border-radius:20px;overflow:hidden;">

              <!-- header gradient -->
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td style="background:linear-gradient(135deg,#6366f1 0%,#8b5cf6 100%);padding:40px 48px 36px;">
                    <table cellpadding="0" cellspacing="0">
                      <tr>
                        <td style="background:rgba(255,255,255,0.15);border-radius:50%;width:48px;height:48px;text-align:center;vertical-align:middle;">
                          <span style="color:white;font-size:22px;line-height:48px;">✓</span>
                        </td>
                        <td style="padding-left:16px;">
                          <h1 style="color:white;margin:0;font-size:22px;font-weight:700;letter-spacing:-0.3px;">Translation complete</h1>
                          <p style="color:rgba(255,255,255,0.7);margin:4px 0 0;font-size:14px;">Your CSV file is ready to download</p>
                        </td>
                      </tr>
                    </table>
                  </td>
                </tr>
              </table>

              <!-- body -->
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td style="padding:40px 48px 32px;">
                    <p style="color:#374151;font-size:16px;line-height:1.7;margin:0 0 32px;">
                      Your translated file is ready. Click the button below to download it.
                    </p>

                    <!-- CTA button -->
                    <table cellpadding="0" cellspacing="0">
                      <tr>
                        <td style="background:linear-gradient(135deg,#6366f1 0%,#8b5cf6 100%);border-radius:10px;">
                          <a href="{download_url}"
                             style="display:block;padding:15px 36px;color:#ffffff;text-decoration:none;font-size:15px;font-weight:600;letter-spacing:0.2px;white-space:nowrap;">
                            Download translated CSV &rarr;
                          </a>
                        </td>
                      </tr>
                    </table>

                    <p style="color:#9ca3af;font-size:13px;margin:28px 0 0;line-height:1.6;">
                      Button not working? Copy and paste this link:<br>
                      <a href="{download_url}" style="color:#6366f1;word-break:break-all;font-size:12px;">{download_url}</a>
                    </p>
                  </td>
                </tr>
              </table>

              <!-- footer -->
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td style="padding:20px 48px 28px;border-top:1px solid #f3f4f6;">
                    <p style="color:#d1d5db;font-size:12px;margin:0;">
                      CSV Translator &middot; Automated message &middot; Do not reply
                    </p>
                  </td>
                </tr>
              </table>

            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.sendmail(smtp_from, to_email, msg.as_string())
