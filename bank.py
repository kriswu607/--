from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import datetime
import time
import os

# 配置
COUPON_URL = "https://psbc.huajifen.com/merchantFront/activitySpike?activityType=周六五折"
CHROME_DRIVER_PATH = r'D:\download\chromedriver-win64\chromedriver-win64\chromedriver.exe'
TARGET_TIME = "09:30:00"

def setup_driver():
    """设置WebDriver"""
    options = webdriver.ChromeOptions()
    options.add_argument('--disable-backgrounding-occluded-windows')
    options.add_argument('--window-size=1920,1080')
    service = Service(executable_path=CHROME_DRIVER_PATH)
    return webdriver.Chrome(service=service, options=options)

def wait_until_target(target_time):
    """等待到目标时间"""
    print(f"等待到目标时间 {target_time} 自动点击确认按钮...")
    while True:
        now = datetime.datetime.now().strftime("%H:%M:%S")
        if now >= target_time:
            print(f"\n到达目标时间: {target_time}，开始执行！")
            return
        print(f"当前时间: {now}，等待: {target_time}", end='\r')
        time.sleep(0.1)  # 更频繁的检查

def find_and_click_confirm_button(driver):
    """查找并点击确认按钮"""
    print("正在查找确认按钮...")
    
    # 多种可能的确认按钮定位方式
    confirm_selectors = [
        # 根据你提供的HTML结构
        'span.btn:not(.btn-gray)',  # 非灰色的按钮
        'div.confirm-bottom-btn span.btn',
        'button:contains("确认")',
        'button:contains("确定")',
        'span:contains("确认")',
        'span:contains("确定")',
        'div[class*="confirm"] button',
        'div[class*="confirm"] span'
    ]
    
    for attempt in range(10):  # 尝试10次
        try:
            # 尝试CSS选择器
            for selector in confirm_selectors:
                try:
                    buttons = driver.find_elements(By.CSS_SELECTOR, selector)
                    for button in buttons:
                        if (button.is_displayed() and 
                            button.is_enabled() and 
                            "已售罄" not in button.text and
                            "售罄" not in button.text):
                            print(f"找到确认按钮: {button.text}")
                            button.click()
                            print("✅ 确认按钮点击成功！")
                            return True
                except:
                    continue
            
            # 尝试XPath
            xpath_selectors = [
                '//span[contains(@class, "btn") and not(contains(@class, "btn-gray"))]',
                '//button[contains(text(), "确认") or contains(text(), "确定")]',
                '//span[contains(text(), "确认") or contains(text(), "确定")]',
                '//div[contains(@class, "confirm-bottom")]//span',
                '//div[contains(@class, "confirm-bottom")]//button'
            ]
            
            for xpath in xpath_selectors:
                try:
                    buttons = driver.find_elements(By.XPATH, xpath)
                    for button in buttons:
                        if (button.is_displayed() and 
                            button.is_enabled() and 
                            "已售罄" not in button.text):
                            print(f"找到确认按钮: {button.text}")
                            button.click()
                            print("✅ 确认按钮点击成功！")
                            return True
                except:
                    continue
            
            print(f"第 {attempt + 1} 次尝试未找到可用按钮，1秒后重试...")
            time.sleep(1)
            
        except Exception as e:
            print(f"查找按钮时出错: {e}")
            time.sleep(1)
    
    return False

def auto_click_confirm(driver):
    """自动点击确认按钮"""
    print("开始执行确认按钮点击任务...")
    
    # 等待页面稳定
    time.sleep(1)
    
    # 尝试点击确认按钮
    if find_and_click_confirm_button(driver):
        print("🎉 确认操作完成！")
        return True
    else:
        print("❌ 未找到可点击的确认按钮")
        
        # 保存截图供调试
        driver.save_screenshot("confirm_button_debug.png")
        print("已保存页面截图: confirm_button_debug.png")
        
        # 显示页面中的按钮信息
        try:
            all_buttons = driver.find_elements(By.XPATH, '//button | //span[contains(@class, "btn")]')
            print("页面中的按钮:")
            for i, btn in enumerate(all_buttons):
                if btn.is_displayed():
                    print(f"  {i+1}. 文本: '{btn.text}', 类: {btn.get_attribute('class')}")
        except:
            pass
            
        return False

def main():
    driver = setup_driver()
    try:
        print("正在打开页面...")
        driver.get(COUPON_URL)
        
        print("\n=== 使用说明 ===")
        print("1. 请手动完成登录")
        print("2. 手动输入验证码")
        print("3. 手动点击抢券按钮")
        print("4. 确保停留在确认页面")
        print("5. 程序将在 9:30 自动点击确认按钮")
        print("================\n")
        
        input("完成以上步骤后按回车键，程序将开始等待目标时间...")
        
        # 等待到目标时间
        wait_until_target(TARGET_TIME)
        
        # 执行确认按钮点击
        success = auto_click_confirm(driver)
        
        if success:
            print("✅ 任务完成！请查看抢券结果")
        else:
            print("❌ 任务失败，请手动点击确认按钮")
            
        input("按回车键退出...")
        
    except Exception as e:
        print(f"程序执行出错: {e}")
        input("按回车键退出...")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()