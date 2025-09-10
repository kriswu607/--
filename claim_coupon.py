from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import datetime
import pytz
import time
import os
import winsound  # Windows声音提醒
from PIL import Image
import io

# 配置
COUPON_URL = "https://psbc.huajifen.com/merchantFront/activitySpike?activityType=周六五折"
CHROME_DRIVER_PATH = r'D:\download\chromedriver-win64\chromedriver-win64\chromedriver.exe'
COUPON_NAME = "月月享商超满50-25"
TARGET_TIME = "09:30:00"

def play_alert_sound():
    """播放提醒声音"""
    try:
        winsound.Beep(1000, 500)  # 频率1000Hz，持续时间500ms
        winsound.Beep(1500, 500)
    except:
        pass

def setup_driver():
    """设置WebDriver"""
    options = webdriver.ChromeOptions()
    options.add_argument('--disable-backgrounding-occluded-windows')
    options.add_argument('--disable-extensions')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_experimental_option("detach", True)
    service = Service(executable_path=CHROME_DRIVER_PATH)
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def capture_captcha_area(driver):
    """精确截取验证码区域"""
    try:
        # 查找验证码区域
        captcha_containers = [
            'div[class*="captcha"]',
            'div[class*="verify"]',
            'div[class*="code"]',
            'div[class*="confirm_captcha"]'
        ]
        
        for selector in captcha_containers:
            try:
                container = WebDriverWait(driver, 2).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                if container.is_displayed():
                    # 截取整个验证码区域
                    screenshot = container.screenshot_as_png
                    with open("captcha_area.png", "wb") as f:
                        f.write(screenshot)
                    print("✓ 验证码区域截图已保存: captcha_area.png")
                    return True
            except:
                continue
        
        # 如果找不到特定区域，截取整个屏幕
        driver.save_screenshot("full_page.png")
        print("✓ 全屏截图已保存: full_page.png")
        return True
        
    except Exception as e:
        print(f"截图失败: {e}")
        return False

def find_and_fill_captcha(driver):
    """查找验证码输入框并等待手动输入"""
    try:
        # 查找输入框
        input_selectors = [
            'input[placeholder*="验证码"]',
            'input[placeholder*="验证"]',
            'input[name*="captcha"]',
            'input[id*="captcha"]',
            'input[type="text"]'
        ]
        
        input_field = None
        for selector in input_selectors:
            try:
                input_field = WebDriverWait(driver, 3).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                if input_field and input_field.is_displayed():
                    break
            except:
                continue
        
        if not input_field:
            print("未找到验证码输入框")
            return False
        
        # 清空输入框并聚焦
        input_field.clear()
        input_field.click()
        
        # 播放声音提醒
        play_alert_sound()
        print("🔊 请听到声音后手动输入验证码！")
        
        # 等待用户手动输入
        start_time = time.time()
        while time.time() - start_time < 30:  # 最多等待30秒
            current_value = input_field.get_attribute("value")
            if current_value and len(current_value.strip()) >= 4:  # 假设验证码至少4位
                print(f"✓ 检测到已输入验证码: {current_value}")
                return True
            time.sleep(0.5)
        
        print("⏰ 等待输入超时")
        return False
        
    except Exception as e:
        print(f"验证码输入处理失败: {e}")
        return False

def handle_captcha_semi_auto(driver):
    """半自动处理验证码：自动截图 + 手动输入"""
    try:
        print("🔄 检测到验证码页面，开始处理...")
        
        # 等待页面加载
        time.sleep(2)
        
        # 截取验证码区域
        if capture_captcha_area(driver):
            # 播放提醒声音
            play_alert_sound()
            print("📸 验证码截图已保存，请查看!")
            
            # 查找并等待手动输入验证码
            if find_and_fill_captcha(driver):
                # 点击确认按钮
                return click_confirm_button(driver)
        
        return False
        
    except Exception as e:
        print(f"验证码处理出错: {e}")
        return False

def click_confirm_button(driver):
    """点击确认按钮"""
    try:
        confirm_selectors = [
            'button:contains("确认")',
            'span:contains("确认")',
            'div[class*="btn"]:not([class*="gray"])',
            'span[class*="btn"]:not([class*="gray"])',
            'button[type="submit"]'
        ]
        
        for selector in confirm_selectors:
            try:
                buttons = driver.find_elements(By.CSS_SELECTOR, selector)
                for button in buttons:
                    if (button.is_displayed() and button.is_enabled() and 
                        "已售罄" not in button.text and "售罄" not in button.text):
                        print(f"🖱️ 点击确认按钮: {button.text}")
                        button.click()
                        return True
            except:
                continue
        
        print("未找到可点击的确认按钮")
        return False
        
    except Exception as e:
        print(f"点击确认按钮失败: {e}")
        return False

def wait_until_target(target_time):
    """等待直到目标时间"""
    tz = pytz.timezone('Asia/Shanghai')
    target = datetime.datetime.strptime(target_time, "%H:%M:%S").time()
    while True:
        now = datetime.datetime.now(tz).time()
        if now >= target:
            print(f"\n⏰ 到达目标时间: {target_time}，开始执行！")
            return
        print(f"🕒 北京时间: {now.strftime('%H:%M:%S')}，等待目标时间: {target_time}...", end='\r')
        time.sleep(0.5)

def grab_coupon(driver):
    """抢券主逻辑"""
    print("\n🎯 开始抢券...")
    for attempt in range(100):  # 增加尝试次数
        try:
            if attempt > 0:
                driver.refresh()
                time.sleep(1)
            
            # 查找优惠券
            coupons = WebDriverWait(driver, 5).until(
                EC.presence_of_all_elements_located((By.XPATH, '//div[contains(@class, "list-item")]'))
            )
            
            coupon_found = False
            for coupon in coupons:
                try:
                    title_element = coupon.find_element(By.XPATH, './/div[contains(@class, "item-title")]')
                    title = title_element.text
                    
                    if COUPON_NAME in title:
                        coupon_found = True
                        button = coupon.find_element(By.XPATH, './/span[contains(@class, "button-bg")]')
                        button_text = button.text
                        
                        if "已抢光" not in button_text and "抢光" not in button_text:
                            print(f"\n🎉 检测到【{title}】可抢，立即点击！")
                            button.click()
                            time.sleep(2)
                            
                            # 处理验证码页面
                            if handle_captcha_semi_auto(driver):
                                return True
                            else:
                                print("🔄 验证码处理失败，继续尝试...")
                                break
                        else:
                            print(f"🔄 尝试 {attempt+1}/100，状态: {button_text}", end='\r')
                            
                except Exception as e:
                    continue
            
            if not coupon_found:
                print(f"🔍 寻找优惠券中... {attempt+1}/100", end='\r')
            
            time.sleep(1)
            
        except Exception as e:
            print(f"\n❌ 页面操作出错: {e}")
            time.sleep(2)
    
    return False

def main():
    driver = setup_driver()
    try:
        print("🌐 正在打开页面...")
        driver.get(COUPON_URL)
        input("👤 请手动登录后按回车键继续（脚本将在指定时间自动执行）...")
        
        wait_until_target(TARGET_TIME)
        
        if grab_coupon(driver):
            print("🎉🎉🎉 抢券成功！请查看订单确认")
            play_alert_sound()
            play_alert_sound()
        else:
            print("❌ 抢券失败")
            
        input("⏹️ 按回车退出...")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()