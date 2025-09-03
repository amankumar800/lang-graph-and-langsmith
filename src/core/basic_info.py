import re
import pypdfium2 as pdfium
import io
from pypdf import PdfReader
import logging
from typing import Dict, List, Optional
import os

# Updated regex patterns (from update.txt)
email_pattern = re.compile(
    r"[A-Za-z0-9]+(?:\s*[._%+-]\s*[A-Za-z0-9]+)*\s*@\s*[A-Za-z0-9-]+(?:\s*\.\s*[A-Za-z0-9-]+)+",
    re.IGNORECASE,
)
# Improved phone regex for Indian phone numbers (from update.txt)
phone_pattern = re.compile(r"(?<!\d)(?:\+91[-\s]?|0)?[6-9]\d(?:[\s-]?\d){8}(?!\d)")

logging.basicConfig(
    level=logging.WARNING,
    format='%(levelname)s: %(message)s',
    handlers=[logging.StreamHandler()]
)

def is_valid_email(email):
    try:
        local, domain = email.split("@")
        domain_parts = domain.split(".")
        # no purely numeric parts
        if any(part.isnumeric() for part in domain_parts):
            return False
        # top-level domain at least 2 chars
        if len(domain_parts[-1]) < 2:
            return False
    except Exception as e:
        print(f"[is_valid_email] Error validating email '{email}': {e}")
        return False
    return True

def normalize_email(email):
    """
    Cleans and normalizes an email address.
    Fixes the issue of incorrectly changing valid two-letter TLDs (like .in) to .com.
    """
    try:
        # remove all whitespace and lowercase
        email = re.sub(r"\s+", "", email).lower()
        local, domain = email.split("@", 1)
        # if top-level domain is too short (e.g. "c"), it might be a typo for .com
        if "." in domain:
            name, ext = domain.rsplit(".", 1)
            # Only correct single-letter TLDs, preserving valid two-letter ones like '.in'
            if len(ext) < 2:
                domain = f"{name}.com"
        return f"{local}@{domain}"
    except (ValueError, IndexError, Exception) as e:
        print(f"[normalize_email] Error normalizing email '{email}': {e}")
        # Return the cleaned email even if splitting fails
        return re.sub(r"\s+", "", email).lower()

def extract_text_from_pdf(pdf_file_path):
    try:
        pdf = pdfium.PdfDocument(pdf_file_path)
        full_text = []
        for page in pdf:
            try:
                full_text.append(page.get_textpage().get_text_bounded())
            except Exception as e:
                print(f"[extract_text_from_pdf] Error extracting text from page: {e}")
                continue
        return "\n".join(full_text)
    except pdfium.PdfiumError as e:
        print(f"⚠️ Could not open PDF: {pdf_file_path} | Error: {e}")
        return ""
    except Exception as e:
        print(f"[extract_text_from_pdf] Unexpected error: {e}")
        return ""

def extract_emails_from_text(text):
    try:
        # Find unique raw emails
        raw_emails = list(dict.fromkeys(email_pattern.findall(text)))
        # Normalize and filter emails
        emails = []
        for email in raw_emails:
            normalized_email = normalize_email(email)
            if is_valid_email(normalized_email):
                emails.append(normalized_email)
        return emails
    except Exception as e:
        print(f"[extract_emails_from_text] Error extracting emails: {e}")
        return []

def extract_phones_from_text(text):
    try:
        return list(dict.fromkeys(phone_pattern.findall(text)))
    except Exception as e:
        print(f"[extract_phones_from_text] Error extracting phone numbers: {e}")
        return []

def format_url(url):
    """
    Standardizes a URL by ensuring it starts with 'https://', ends with '/',
    and removes the 'www.' subdomain for consistency.
    """
    if not url.startswith('http'):
        url = 'https://' + url
    url = url.replace('http://', 'https://')
    url = url.replace('https://www.', 'https://')
    if not url.endswith('/'):
        url = url + '/'
    return url

def extract_github_and_linkedin_links(pdf_file_path):
    """
    Extracts GitHub and LinkedIn links from a PDF using pypdf.
    Returns two lists: github_links, linkedin_links.
    """
    github_links = set()
    linkedin_links = set()
    try:
        with open(pdf_file_path, "rb") as f:
            reader = PdfReader(f)
            url_regex = re.compile(r'https?://[^\s/$.?#].[^\s]*|www\.[^\s/$.?#].[^\s]*', re.IGNORECASE)
            linkedin_regex = re.compile(r'linkedin\.com\s*/\s*(?:in|company)\s*/\s*[a-zA-Z0-9\-_]+/?', re.IGNORECASE)
            for page in reader.pages:
                # Embedded links
                if "/Annots" in page:
                    for annot in page["/Annots"]:
                        annot_obj = annot.get_object()
                        if annot_obj.get("/Subtype") == "/Link":
                            if "/A" in annot_obj:
                                action = annot_obj["/A"]
                                if action.get("/S") == "/URI":
                                    uri = action.get("/URI")
                                    if uri:
                                        if "github.com" in uri:
                                            github_links.add(uri)
                                        elif "linkedin.com" in uri:
                                            linkedin_links.add(format_url(uri))
                # Plain text links
                page_text = page.extract_text()
                if page_text:
                    for link in url_regex.findall(page_text):
                        if "github.com" in link:
                            github_links.add(link)
                        elif "linkedin.com" in link:
                            linkedin_links.add(format_url(link))
                    for link in linkedin_regex.findall(page_text):
                        clean_link = re.sub(r'\s', '', link)
                        linkedin_links.add(format_url(clean_link))
        return sorted(list(github_links)), sorted(list(linkedin_links))
    except Exception as e:
        print(f"[extract_github_and_linkedin_links] Error extracting links: {e}")
        return [], []

def extract_basic_info(pdf_file_path):
    """Extract basic information from PDF."""
    try:
        text = extract_text_from_pdf(pdf_file_path)
        if not text:
            print(f"⚠️ No text extracted: {os.path.basename(pdf_file_path)}")
            return {"emails": [], "phones": [], "github": [], "linkedin": []}

        try:
            emails = extract_emails_from_text(text)
            phones = extract_phones_from_text(text)
            github_links, linkedin_links = extract_github_and_linkedin_links(pdf_file_path)
        except Exception as e:
            print(f"⚠️ Info extraction error: {e}")
            return {"emails": [], "phones": [], "github": [], "linkedin": []}

        return {
            "emails": emails,
            "phones": phones,
            "github": github_links,
            "linkedin": linkedin_links
        }
    except Exception as e:
        print(f"❌ Basic info extraction failed: {e}")
        return {"emails": [], "phones": [], "github": [], "linkedin": []}
