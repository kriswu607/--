import requests
import base64
import json
import time
from PIL import Image, ImageFilter, ImageOps
import os

def preprocess_image(image_path):
    """
    预处理验证码图片以提高识别率
    """
    try:
        # 打开图片
        img = Image.open(image_path)
        
        # 转换为灰度图
        if img.mode != 'L':
            img = img.convert('L')
        
        # 二值化处理 - 调整阈值以适应验证码
        threshold = 160  # 这个值可能需要根据你的验证码调整
        img = img.point(lambda p: p > threshold and 255)
        
        # 去噪
        img = img.filter(ImageFilter.MedianFilter(size=3))
        
        # 增强对比度
        img = ImageOps.autocontrast(img)
        
        # 保存处理后的图片
        processed_path = "captcha_processed.png"
        img.save(processed_path)
        print("✓ 图片预处理完成")
        
        return processed_path
        
    except Exception as e:
        print(f"图片预处理失败: {e}")
        return image_path  # 如果预处理失败，返回原图

def baidu_ocr(image_path, api_key, secret_key, retry_count=2):
    """
    使用百度OCR识别验证码（带重试机制）
    """
    for attempt in range(retry_count):
        try:
            print(f"第 {attempt + 1} 次尝试识别...")
            
            # 获取access token
            token_url = f"https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={api_key}&client_secret={secret_key}"
            response = requests.get(token_url, timeout=10)
            token_data = response.json()
            
            if 'error' in token_data:
                print(f"获取token失败: {token_data['error_description']}")
                return None
                
            access_token = token_data.get("access_token")
            if not access_token:
                print("无法获取access token")
                return None
            
            # 读取图片并base64编码
            with open(image_path, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode()
            
            # 调用OCR接口
            ocr_url = f"https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic?access_token={access_token}"
            headers = {'Content-Type': 'application/x-www-form-urlencoded'}
            
            data = {
                'image': image_data,
                'language_type': 'auto',  # 自动检测语言（包含英文和数字）
                'detect_direction': 'false',
                'detect_language': 'true',  # 启用语言检测
                'paragraph': 'false',
                'probability': 'false'
            }
            
            response = requests.post(ocr_url, headers=headers, data=data, timeout=30)
            result = response.json()
            
            print("百度OCR原始响应:", json.dumps(result, ensure_ascii=False, indent=2))
            
            # 检查错误
            if 'error_code' in result:
                error_msg = result.get('error_msg', '未知错误')
                print(f"OCR接口错误: {error_msg} (错误码: {result['error_code']})")
                
                # 如果是配额不足错误，直接返回
                if result['error_code'] in [17, 18]:  # 每天配额不足、QPS限制
                    return None
                continue
            
            if 'words_result' in result and result['words_result']:
                # 提取所有识别结果并合并
                texts = [item['words'] for item in result['words_result']]
                combined_text = ''.join(texts).replace(' ', '').strip()
                
                # 过滤掉非字母数字字符
                filtered_text = ''.join([c for c in combined_text if c.isalnum()])
                
                if filtered_text:
                    print(f"✓ 识别成功: '{filtered_text}'")
                    return filtered_text
                else:
                    print("识别结果为空或只包含特殊字符")
            else:
                print("未识别到任何文字")
                
            # 如果识别失败，等待一会儿再重试
            time.sleep(1)
            
        except requests.exceptions.Timeout:
            print("请求超时")
        except requests.exceptions.ConnectionError:
            print("网络连接错误")
        except Exception as e:
            print(f"识别过程中出现异常: {e}")
    
    return None

def enhanced_baidu_ocr(image_path, api_key, secret_key):
    """
    增强版百度OCR：先预处理图片再识别
    """
    # 先尝试直接识别
    result = baidu_ocr(image_path, api_key, secret_key)
    if result:
        return result
    
    # 如果直接识别失败，尝试预处理后识别
    print("直接识别失败，尝试预处理图片...")
    processed_path = preprocess_image(image_path)
    
    if processed_path != image_path:
        return baidu_ocr(processed_path, api_key, secret_key)
    
    return None

# 使用示例
if __name__ == "__main__":
    # 你的API密钥
    api_key = "kM1H4aMLKlBNYctoMbHQgQzw"
    secret_key = "2cXVDUPkL0INjVg73ZUhChQi1rzCiHNR"
    
    # 验证码图片路径
    image_path = "captcha_manual.png"
    
    # 检查文件是否存在
    if not os.path.exists(image_path):
        print(f"❌ 文件不存在: {image_path}")
        # 列出当前目录的文件
        print("当前目录文件:", os.listdir('.'))
    else:
        print("✓ 找到验证码图片")
        
        # 识别验证码
        result = enhanced_baidu_ocr(image_path, api_key, secret_key)
        
        if result:
            print(f"🎯 最终识别结果: {result}")
        else:
            print("❌ 所有尝试都失败了")
            
            # 显示图片信息用于调试
            try:
                img = Image.open(image_path)
                print(f"图片信息: 尺寸={img.size}, 模式={img.mode}")
            except:
                print("无法打开图片文件")