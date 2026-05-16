# coding:utf-8

import os
import re
import csv
import time
import random
from typing import Dict, List, Tuple

import pandas as pd
from lxml import etree

# ---- Selenium 相关导入（Firefox 版本） ----
from selenium.webdriver import Firefox
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support import ui
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, WebDriverException


# =========================
# 0. Firefox 浏览器配置
# =========================
def build_driver(binary_path: str = r'D:\火狐浏览器\firefox.exe') -> Firefox:
    """
    构造 Firefox 驱动（禁图、eager 加载、超时）
    - 注意：不要再使用 chromium 的 blink-settings 或 AutomationControlled 等参数
    """
    opts = FirefoxOptions()
    opts.binary_location = binary_path

    # 关闭图片加载（Firefox 需要用首选项）
    opts.set_preference("permissions.default.image", 2)
    # 减少页面等待：DOM Ready 即返回
    opts.page_load_strategy = "eager"

    # 如需无头，取消下一行注释
    # opts.add_argument("-headless")

    driver = Firefox(options=opts)
    # 统一设置页面/脚本超时
    driver.set_page_load_timeout(25)
    driver.set_script_timeout(25)
    return driver


# =========================
# 1. 常量 & 目标配置
# =========================
# 在当前路径下创建 data 文件夹
if not os.path.exists('./data'):
    os.mkdir('./data')

#
provinces_code_dict: Dict[str, str] = {
    '厦门': '682',
}

# 待搜索关键词（岗位或技术关键词皆可）
DEFAULT_KEYWORDS = [
    # 大数据 / 数据方向
    '数据工程师', 'BI工程师', 'ETL工程师', 'Hadoop', '爬虫工程师', '数据采集',
    '数据仓库', '数据库开发', '数据分析师', '数据架构师', '数据开发', '数据挖掘',

    # 人工智能 / 算法
    '人工智能工程师', '机器视觉', '机器学习', '深度学习', '自然语言处理',
    '搜索算法', '推荐算法', '图像识别', '音视频算法', '语音识别', '导航算法',
    '机器人算法', '智能驾驶系统工程师','大模型',

    # 计算机 / 软件研发
    '软件研发', '架构师', '全栈工程师', '嵌入式软件开发','后端开发工程师',
    '配置管理', '系统集成', '云计算',
    '研发经理',
    '前端开发', 'Web前端', 'HTML5', 'JavaScript',
    'Android', 'iOS', 'COCOS2DX', 'U3D', 'UE4', '微信开发', '小程序开发', '小游戏开发',
    '移动开发', '鸿蒙开发工程师',

    # 编程语言方向
    'Java', 'PHP', 'Python', '.NET', 'C', 'C#', 'Delphi', 'Erlang',
    'GIS', 'Golang', 'Mano', 'Node.js', 'Perl', 'Ruby', 'VB',
]



# =========================
# 2. 工具函数：安全加载 URL（带重试）
# =========================
def safe_get(driver: Firefox, url: str, max_retries: int = 3, backoff: Tuple[float, float] = (1.5, 4.0)) -> bool:
    """
    进入 URL，自动处理 netTimeout / about:neterror，并做指数退避重试。
    返回 True 表示页面可用，False 表示失败。
    """
    for attempt in range(1, max_retries + 1):
        try:
            driver.get(url)
            cur = driver.current_url
            if cur.startswith("about:neterror"):
                raise WebDriverException("about:neterror encountered")
            return True
        except (TimeoutException, WebDriverException) as e:
            if attempt == max_retries:
                print(f"[safe_get] 最终失败: {e}")
                return False
            sleep_s = random.uniform(*backoff) * attempt
            print(f"[safe_get] 第 {attempt} 次失败，{sleep_s:.1f}s 后重试 -> {url}")
            # 尝试停止加载，避免卡死
            try:
                driver.execute_script("window.stop();")
            except Exception:
                pass
            time.sleep(sleep_s)
    return False


# =========================
# 3. 登录流程（需要人工输入验证码）
# =========================
def login(driver: Firefox, url: str) -> None:
    """ 进入登录页，手机+验证码手动登录，登录后继续调用 get_city_job """
    driver.get(url)
    print('进入登录页面')
    time.sleep(4)

    # 手机号输入
    user_name = driver.find_element(By.XPATH, '//*[@id="register-sms-1_input_1_phone"]')
    phone = input("请输入手机号：")
    user_name.send_keys(phone)

    # 短信验证码输入
    password = driver.find_element(By.XPATH, '//*[@id="register-sms-1_input_2_validate_code"]')
    goon = input("请输入验证码（1分钟内有效）：")
    password.send_keys(goon)
    time.sleep(6)

    # “阅读并接受”+“登录”按钮（根据当前界面结构可能需要调整）
    button = driver.find_elements(By.XPATH, '//*[@id="accept"]')
    if button:
        button[0].click()
    button1 = driver.find_elements(By.XPATH, '//*[@id="zpPassportWidgetContainer"]/div/div/div/div/div[2]/div/div/div/p_submit/div/button')
    if button1:
        button1[0].click()

    time.sleep(6)
    # 登录后继续
    get_city_job(driver)


# =========================
# 4. 城市+关键词主控
# =========================
def get_city_job(driver: Firefox, keywords: List[str] = None) -> None:
    """ 遍历关键词，逐城市调用翻页抓取 """
    print('进入 get_city_job 函数！')
    keywords = keywords or DEFAULT_KEYWORDS

    for kw in keywords:
        get_allcity(driver, kw)


def get_allcity(driver: Firefox, company_name: str) -> None:
    """ 遍历省份，逐个调用分页抓取 """
    print('进入 get_allcity 函数')
    selected_areas = provinces_code_dict.keys()
    for area in selected_areas:
        crawl_area_keyword(driver, area, company_name, max_pages=60, stop_when_few=True)


# =========================
# 5. 分页抓取（URL 直达），不再点击“下一页”，不再 refresh()
# =========================
def crawl_area_keyword(
    driver: Firefox,
    area: str,
    kw: str,
    max_pages: int = 50,
    stop_when_few: bool = True
) -> None:
    """
    通过构造 URL 的方式直接访问每一页：
    https://sou.zhaopin.com/?jl={省份代码}&kw={关键词}&p={页码}
    并采用 parse() 解析当页，返回记录数，用于启发式停止。
    """
    print(f'当前城市：{area}  关键词：{kw}')
    base = f'https://sou.zhaopin.com/?jl={provinces_code_dict[area]}&kw={kw}&p='
    last_first_job = None   # 用于检测页面是否真的翻页
    consec_few_pages = 0    # 连续“结果很少”的页数计数

    for page in range(1, max_pages + 1):
        url = base + str(page)
        ok = safe_get(driver, url)
        if not ok:
            print(f'页面打开失败，跳过：{url}')
            break

        # 等待列表出现
        try:
            WebDriverWait(driver, 20).until(
                EC.visibility_of_element_located((By.CLASS_NAME, 'positionlist'))
            )
        except TimeoutException:
            print(f'超过等待时间，列表未出现：{url}')
            break

        html = driver.page_source
        root = etree.HTML(html)

        # 取第一页职位名作“已翻页”检测（可选）
        first_jobs = [t.strip() for t in root.xpath('//div[@class="positionlist"]//div[@class="jobinfo__top"]/a/text()') if t.strip()]
        if last_first_job and first_jobs and first_jobs[0] == last_first_job:
            print(f'检测到第一页与上一页相同（疑似未翻页或被限流），终止：{url}')
            break
        if first_jobs:
            last_first_job = first_jobs[0]

        # 解析当前页面并写入 CSV
        total_this_page = parse(html, kw, area)
        print(f'第 {page} 页解析完成，记录数：{total_this_page}')

        # 启发式停止：连续两页 < 15 条视为到底
        # if stop_when_few:
        #     if total_this_page < 15:
        #         consec_few_pages += 1
        #         if consec_few_pages >= 2:
        #             print('连续两页结果较少，视为到尾页，停止。')
        #             break
        #     else:
        #         consec_few_pages = 0

        # 人类行为随机停顿，降低风控概率
        time.sleep(random.uniform(1.2, 2.6))

        # 检查“下一页”按钮是否被置灰（最后一页逻辑）
        try:
            next_btn = driver.find_element(By.XPATH, '//a[contains(@class,"soupager__btn") and contains(text(),"下一页")]')
            # 如果 class 里带有 disabled 或者按钮本身不可点击，则说明到最后一页
            if "disabled" in next_btn.get_attribute("class"):
                print("检测到下一页按钮已置灰 -> 最后一页，停止翻页。")
                break
        except Exception:
            # 如果根本没有找到“下一页”按钮，也视为最后一页
            print("未找到下一页按钮 -> 可能已到最后一页，停止。")
            break



# =========================
# 6. 页面解析（逐卡片，相对 XPath）
# =========================
def normalize_text(x):
    """ 安全 strip：非字符串先转成字符串 """
    if x is None:
        return ""
    if not isinstance(x, str):
        x = str(x)
    return x.replace('\n', '').replace('\t', '').strip()


def parse(html: str, company_name: str, area: str) -> int:
    """
    统一入口：根据页面结构解析职位卡片列表，并返回“本页写入条数”。
    这里直接使用新版结构（jobinfo__top / companyinfo__top 等）。
    如需兼容老结构，可检测标志后调用 parse_old（示意保留）。
    """
    root = etree.HTML(html)
    container_list = root.xpath('//div[@class="positionlist"]')
    if not container_list:
        print("没有找到职位列表容器 positionlist")
        return 0

    container = container_list[0]
    # 以职位卡片为单位遍历；具体卡片 class 名称可能会有变化，做多种尝试
    cards = container.xpath('.//div[contains(@class, "listitem")]')
    if not cards:
        # 回退：部分页面可能使用 <li> 或不同结构
        cards = container.xpath('.//div[contains(@class,"joblist")]//div[contains(@class,"item")]')
    if not cards:
        # 如果仍为空，尝试直接使用顶层信息（不推荐，但做容错）
        return parse_new_fallback(root, company_name, area)

    written = 0
    for card in cards:
        try:
            item = extract_card_fields(card, area)
            if item:
                write_csv(item, company_name)
                written += 1
        except Exception as e:
            # 单卡片异常不中断全页
            print(f"[parse] 单卡片解析异常：{e}")
            continue

    return written


def extract_card_fields(card, area: str) -> Dict[str, str]:
    """
    在“单个职位卡片节点”下，使用相对 XPath 提取字段，避免跨卡片串位。
    若目标站点前端有调整，优先在这里调整 XPath。
    """
    # 岗位名称
    position = card.xpath('.//div[@class="jobinfo__top"]/a/text()')
    # 公司名称
    company = card.xpath('.//div[@class="companyinfo__top"]/a/text()')
    # 薪资
    money = card.xpath('.//div[@class="jobinfo__top"]/p/text()')
    # 城市/地点（有的放在 other-info-item，有的放在列表）
    city = card.xpath('.//div[@class="jobinfo__other-info-item"]/span/text()')
    if not city:
        city = card.xpath('.//div[@class="jobinfo__other-info"]//span/text()')

    # 经验、学历（可能在其他 info 的固定次序）
    experience = card.xpath('.//div[@class="jobinfo__other-info"]/div[2]/text()')
    education = card.xpath('.//div[@class="jobinfo__other-info"]/div[3]/text()')

    # 企业性质（标签1），公司规模（标签2）
    scale = card.xpath('.//div[@class="companyinfo__tag"]/div[1]/text()')
    people = card.xpath('.//div[@class="companyinfo__tag"]/div[2]/text()')

    # 任职要求（技能标签）
    yaoqiu = card.xpath('.//div[@class="jobinfo__tag"]//text()')

    # 行业（有时出现在 companyinfo 的第三个 div）
    hangye = card.xpath('.//div[@class="companyinfo"]/div[2]/div[3]/text()')

    # HR & 回复速度（如果存在 staff 模块）
    hr = card.xpath('.//*[@class="companyinfo__staff"]/div[2]/text()')
    huifu = card.xpath('.//*[@class="companyinfo__staff"]/div[3]/text()')

    # 规范化文本
    position_ = normalize_text(position[0]) if position else ""
    company_ = normalize_text(company[0]) if company else ""
    money_ = normalize_text(money[0]) if money else ""
    city_ = normalize_text(city[0]) if city else ""
    experience_ = normalize_text(experience[0]) if experience else ""
    education_ = normalize_text(education[0]) if education else ""
    scale_ = normalize_text(scale[0]) if scale else ""
    people_ = normalize_text(people[0]) if people else ""
    yaoqiu_ = normalize_text(" ".join([normalize_text(t) for t in yaoqiu])) if yaoqiu else ""
    hangye_ = normalize_text(hangye[0]) if hangye else ""
    hr_ = normalize_text(hr[0]) if hr else ""
    huifu_ = normalize_text(huifu[0]) if huifu else ""

    # 兼容：有时“公司规模”字段位置会被“企业性质”替换，导致 people_ 非“xx人…”
    # 用正则判断是否像“xx人”信息，若不是，则与 scale_ 互换（原逻辑保留并更稳一些）
    if people_ and (not re.search(r'\d+\s*人', people_)):
        # 可能 people_ 实际是“性质”，则交换
        people_, scale_ = scale_, people_
        # 若交换后 people_ 仍不含“人”，则保留但标注为空也行，这里不再强制

    item = {
        '岗位名称': position_,
        '公司名称': company_,
        '薪资': money_,
        '所在城市': city_,
        '工作经验': experience_,
        '学历': education_,
        '企业性质': scale_,
        '公司规模': people_,
        '任职要求': yaoqiu_,
        '所属行业': hangye_,
        'HR': hr_,
        '回复速度': huifu_,
        '城市': area  # 外部传入的省份（便于维度分析）
    }
    # 过滤：岗位/公司为空时可能是广告或空卡片，可根据需要丢弃
    if not position_ and not company_:
        return {}
    return item


def parse_new_fallback(root, company_name: str, area: str) -> int:
    """
    兜底：当找不到卡片节点时，退回到“全局 XPath 列表并 zip”的解析方式。
    注意：这类方式更容易串位，因此仅作兜底。
    """
    divs = root.xpath('//div[@class="positionlist"]')
    written = 0
    items = {}

    for div in divs:
        position = [normalize_text(p) for p in div.xpath('.//div[@class="jobinfo__top"]/a/text()')]
        company = [normalize_text(c) for c in div.xpath('.//div[@class="companyinfo__top"]/a/text()')]
        money = [normalize_text(m) for m in div.xpath('.//div[@class="jobinfo__top"]/p/text()')]
        city = [normalize_text(c) for c in div.xpath('.//div[@class="jobinfo__other-info-item"]/span/text()')]
        experience = [normalize_text(e) for e in div.xpath('.//div[@class="jobinfo__other-info"]/div[2]/text()')]
        education = [normalize_text(e) for e in div.xpath('.//div[@class="jobinfo__other-info"]/div[3]/text()')]
        scale = [normalize_text(s) for s in div.xpath('.//div[@class="companyinfo__tag"]/div[1]/text()')]
        people = [normalize_text(p) for p in div.xpath('.//div[@class="companyinfo__tag"]/div[2]/text()')]
        yaoqiu = [normalize_text(y) for y in div.xpath('.//div[@class="jobinfo__tag"]//text()')]
        hangye = [normalize_text(h) for h in div.xpath('.//div[@class="companyinfo"]/div[2]/div[3]/text()')]

        # 由于是全局列表，数量可能不等，使用 zip 可能截断；这里只做兜底
        for position_, company_, money_, city_, experience_, education_, scale_, people_ in zip(
            position, company, money, city, experience, education, scale, people
        ):
            if people_ and (not re.search(r'\d+\s*人', people_)):
                people_, scale_ = scale_, people_

            items = {
                '岗位名称': position_,
                '公司名称': company_,
                '薪资': money_,
                '所在城市': city_,
                '工作经验': experience_,
                '学历': education_,
                '企业性质': scale_,
                '公司规模': people_,
                '任职要求': " ".join(yaoqiu) if yaoqiu else "",
                '所属行业': hangye[0] if hangye else "",
                'HR': "",
                '回复速度': "",
                '城市': area
            }
            write_csv(items, company_name)
            written += 1
    return written


# =========================
# 7. CSV 写入（追加，自动 header）
# =========================
def write_csv(items: Dict[str, str], company_name: str) -> None:
    """
    把单条 items 追加写入 ./data/{company_name}.csv
    - 首次写入包含表头，后续不再写
    - 使用 pandas 以避免字段顺序/编码问题
    """
    file_name = company_name + '.csv'
    file_path = os.path.join('./data', file_name)

    df = pd.DataFrame([items])
    if os.path.exists(file_path):
        df.to_csv(file_path, mode='a', header=False, index=False, encoding='utf-8_sig')
    else:
        df.to_csv(file_path, mode='w', index=False, encoding='utf-8_sig')


# =========================
# 8. 入口
# =========================
if __name__ == '__main__':
    # 1) 启动 Firefox
    chrome = build_driver(binary_path=r'D:\火狐浏览器\firefox.exe')

    # 2) 登录（人工验证码）
    login_url = 'https://passport.zhaopin.com/login?bkUrl=%2F%2Fi.zhaopin.com%2Fblank%3Fhttps%3A%2F%2Fwww.zhaopin.com%2Fbeijing%2F'
    try:
        login(chrome, login_url)
    except Exception as e:
        print(f"[main] 登录流程异常：{e}")
    finally:
        # 脚本运行完毕后，如需保留会话可注释掉 close()
        try:
            chrome.close()
        except Exception:
            pass
