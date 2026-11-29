import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from bs4 import BeautifulSoup
from pathlib import Path
from urllib.parse import urljoin, urldefrag
import time
import re

# ================= 設定區 =================
# 只要替換成任何 Chabad 系列／目錄頁網址即可自動抓取底下所有正文頁面
START_URL = "https://www.chabad.org/library/tanya/tanya_cdo/aid/460068/jewish/Likutei-Amarim.htm"

OUTPUT_HTML = "Chabad_Inner_Content.html"
OUTPUT_URLS_TXT = "Collected_Article_URLs.txt"
FAILED_URLS_TXT = "Failed_URLs.txt"
# ==========================================

ARTICLE_SELECTOR = '[itemprop="articleBody"], .article-body-print, .co_body'


def collect_links_from_index(driver, start_url):
    """
    取代原本的瀏覽器 Console JS：
    在線上開啟總覽頁，自動蒐集所有不重複、無 #comments 的候選文章連結。
    """
    print(f"正在開啟總覽頁面蒐集連結：\n{start_url}")
    driver.get(start_url)

    # 等待頁面上的連結載入完成（若遇到安全驗證，可於視窗中手動點擊通過）
    WebDriverWait(driver, 30).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, 'a[href*="/aid/"]')) > 0
    )
    time.sleep(1.5)

    soup = BeautifulSoup(driver.page_source, "html.parser")

    # 移除全站頁首、頁尾與導覽列，避免抓到無關的網站選單連結
    for noise in soup.select("header, nav, footer, #header, #footer, .header, .footer"):
        noise.decompose()

    clean_start_url = urldefrag(start_url)[0].rstrip("/")
    seen_urls = set()
    collected = []

    for a in soup.find_all("a", href=True):
        raw_href = a["href"].strip()
        if not raw_href or raw_href.startswith(("javascript:", "mailto:", "#")):
            continue

        # 轉為完整網址並去除 #comments 等錨點參數
        full_url = urljoin(start_url, raw_href)
        clean_url = urldefrag(full_url)[0]

        # 跳過總覽頁本身與重複網址
        if clean_url.rstrip("/") == clean_start_url or clean_url in seen_urls:
            continue

        # 僅保留 Chabad 庫內帶有 aid 與 .htm 的內容頁網址
        if not re.search(
                r"^https?://www\.chabad\.org/library/.+?/aid/\d+/jewish/[^/?#]+\.htm$",
                clean_url,
                re.IGNORECASE,
        ):
            continue

        seen_urls.add(clean_url)
        link_text = " ".join(a.stripped_strings)
        collected.append((clean_url, link_text))

    return collected


def extract_page_title(soup, fallback_text, url):
    """優先從文章頁內的 <h1> 取得完整標題，若無則使用連結文字或網址 slug。"""
    h1 = (
            soup.select_one("h1.article-header__title")
            or soup.select_one('[itemprop="headline"]')
            or soup.select_one("h1")
    )
    if h1:
        title = " ".join(h1.stripped_strings)
        if title:
            return title

    if fallback_text:
        return fallback_text

    slug_match = re.search(r"/jewish/([^/]+)\.htm$", url, re.IGNORECASE)
    return slug_match.group(1).replace("-", " ") if slug_match else url


def extract_article(soup):
    """只找文章正文，不抓網站其他區域。"""
    article = (
            soup.select_one('[itemprop="articleBody"]')
            or soup.select_one(".article-body-print")
            or soup.select_one(".co_body")
    )

    if article is None:
        return []

    # 刪除非正文元素
    for tag in article.select(
            "script, style, iframe, nav, footer, form, button, noscript"
    ):
        tag.decompose()

    block_tags = ["h1", "h2", "h3", "h4", "p", "li", "blockquote"]
    blocks = []

    for element in article.find_all(block_tags):
        if element.find(block_tags):
            continue
        text = " ".join(element.stripped_strings)
        if text:
            blocks.append(text)

    if not blocks:
        text = article.get_text("\n", strip=True)
        blocks = [line.strip() for line in text.splitlines() if line.strip()]

    return blocks


def is_hebrew(text):
    """判斷段落是否包含希伯來文。"""
    return len(re.findall(r"[\u0590-\u05FF]", text)) > 0


def main():
    print("準備啟動瀏覽器...")

    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.page_load_strategy = "eager"

    driver = None
    valid_urls = []
    failed = []
    success = 0

    html_output = [
        "<!DOCTYPE html>",
        "<html>",
        "<head>",
        "<meta charset='utf-8'>",
        "<title>Chabad Inner Content</title>",
        "<style>",
        "  body { font-family: 'Arial', sans-serif; line-height: 1.6; padding: 20px; color: #333; }",
        "  p { margin-bottom: 12px; font-size: 13px; }",
        "  .rtl { direction: rtl; text-align: right; font-family: 'Times New Roman', serif; }",
        "  .page-break { page-break-after: always; break-after: page; }",
        "  .chapter-divider { border-bottom: 2px solid #ddd; margin-bottom: 20px; padding-bottom: 10px; color: #1e3a8a; }",
        "</style>",
        "</head>",
        "<body>",
    ]

    try:
        driver = uc.Chrome(options=options)
        driver.set_page_load_timeout(45)

        # 第一階段：線上自動蒐集所有候選連結
        candidate_links = collect_links_from_index(driver, START_URL)
        print(f"\n🎉 從總覽頁共蒐集到 {len(candidate_links)} 個不重複候選連結，開始進入各頁檢查並抓取正文...")

        # 第二階段：逐一進入連結，只保留有正文的頁面並寫入 HTML
        for i, (url, fallback_text) in enumerate(candidate_links, start=1):
            print(f"\n檢查並抓取 {i}/{len(candidate_links)}")
            print(url)

            try:
                driver.get(url)

                # 等待正文出現（無正文區塊則自動逾時略過）
                WebDriverWait(driver, 20).until(
                    lambda d: any(
                        (e.get_attribute("innerText") or "").strip()
                        for e in d.find_elements(By.CSS_SELECTOR, ARTICLE_SELECTOR)
                    )
                )

                time.sleep(1)

                soup = BeautifulSoup(driver.page_source, "html.parser")
                content = extract_article(soup)

                if not content:
                    print("⏭️ 略過（無有效正文段落）")
                    continue

                chapter_title = extract_page_title(soup, fallback_text, url)
                valid_urls.append(url)
                success += 1

                # 非第一篇時先插入分頁符號
                if success > 1:
                    html_output.append("<div class='page-break'></div>")

                html_output.append(
                    f"<h2 class='chapter-divider'>{success}. {chapter_title}</h2>"
                )

                for text in content:
                    if is_hebrew(text):
                        html_output.append(f"<p class='rtl'>{text}</p>")
                    else:
                        html_output.append(f"<p>{text}</p>")

                print(f"✅ 成功提取 [{chapter_title}]（共 {len(content)} 個段落）")
                time.sleep(1.5)

            except Exception as e:
                print(f"⏭️ 略過或抓取失敗：{e}")
                failed.append(url)
                continue

        html_output.append("</body>")
        html_output.append("</html>")

        # 儲存最終 HTML 與有效正文網址清單
        output_path = Path(OUTPUT_HTML)
        output_path.write_text("\n".join(html_output), encoding="utf-8")
        Path(OUTPUT_URLS_TXT).write_text("\n".join(valid_urls), encoding="utf-8")

        print("\n========== 完成 ==========")
        print(f"成功保留正文頁數：{success}/{len(candidate_links)}")
        print(f"略過／失敗頁數：{len(failed)}")
        print(f"HTML 檔案已儲存：{output_path.resolve()}")
        print(f"有效正文網址已備份：{Path(OUTPUT_URLS_TXT).resolve()}")

        if failed:
            Path(FAILED_URLS_TXT).write_text("\n".join(failed), encoding="utf-8")

    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass


if __name__ == "__main__":
    main()
