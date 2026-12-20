import imaplib
import email
import os
import urllib.request
from ftplib import FTP_TLS
import socket

# Supplier stock files are fetched in three ways:
#   email_supplier_1 / email_supplier_2 : newest email attachment (IMAP)
#   web_supplier                        : public CSV over HTTPS
#   ftp_supplier                        : file on an FTPS server
# Servers, subjects, file names and URLs come from config.yaml ("suppliers" section);
# usernames and passwords come from environment variables.


def download_email_attachment(imap_server, subject, attachment_name, save_path):
    """Save the named attachment from the newest email whose subject matches."""
    mail = imaplib.IMAP4_SSL(imap_server)
    mail.login(os.environ.get("SMTP_USER"), os.environ.get("SMTP_PASSWORD"))
    mail.select("INBOX")
    status, messages = mail.search(None, f'(SUBJECT "{subject}")')
    email_ids = messages[0].split()
    if not email_ids:
        print(f"No matching emails found for: {subject}")
    else:
        _, data = mail.fetch(email_ids[-1], '(RFC822)')
        msg = email.message_from_bytes(data[0][1])
        for part in msg.walk():
            if part.get_content_maintype() == 'multipart':
                continue
            if part.get('Content-Disposition') is None:
                continue
            if part.get_filename() != attachment_name:
                continue
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            with open(save_path, 'wb') as f:
                f.write(payload)
            print(f"Downloaded newest {os.path.basename(save_path)}")
    mail.logout()


def download_http(url, save_path):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        "Accept": "text/csv,*/*;q=0.8"
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as response, open(save_path, "wb") as f:
        f.write(response.read())
    print(f"Downloaded {os.path.basename(save_path)} successfully")


def download_ftp(remote_file, save_path):
    socket.setdefaulttimeout(30)
    ftp = FTP_TLS()
    ftp.connect(os.environ.get("FTP_SUPPLIER_HOST"), 21)
    ftp.login(os.environ.get("FTP_SUPPLIER_USER"), os.environ.get("FTP_SUPPLIER_PASS"))
    ftp.prot_p()          # encrypt data channel
    ftp.set_pasv(True)
    with open(save_path, "wb") as f:
        ftp.retrbinary(f"RETR {remote_file}", f.write)
    ftp.quit()
    print(f"Downloaded {os.path.basename(save_path)} successfully")


def supplDownload(config):
    dl = config["downloads"]
    sup = config["suppliers"]
    paths = config["paths"]
    imap_server = config["public"]["imap_server"]
    os.makedirs(config["public"]["base_dir"], exist_ok=True)

    for key in ("email_supplier_1", "email_supplier_2"):
        if dl.get(key):
            download_email_attachment(imap_server, sup[key]["subject"], sup[key]["attachment"],
                                      paths[f"{key}_file"])
    if dl.get("web_supplier"):
        download_http(sup["web_supplier"]["url"], paths["web_supplier_file"])
    if dl.get("ftp_supplier"):
        download_ftp(sup["ftp_supplier"]["remote_file"], paths["ftp_supplier_file"])
    return "Required suppliers have been downloaded successfully"
