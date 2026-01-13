#!/usr/bin/env python
import time
import threading
import pyautogui
import cv2
import numpy as np
import keyboard

# 전역 변수 설정
# health_region: 체력 게이지 영역 (좌측, 상단, 너비, 높이)
health_region = None  # 사용자가 캘리브레이션을 통해 지정할 영역
potion_key = None     # 체력 포션 사용을 위한 키 (사용자 지정)
red_threshold = 20    # 체력 잔여량을 판단하기 위한 빨간색 픽셀 비율 임계값 (% 단위, 사용자가 캘리브레이션 후 조정 필요)

def calibrate_health_region():
    """
    체력 게이지의 영역을 캘리브레이션하는 함수.
    사용자가 'c' 키를 눌러서 영역의 좌상단과 우하단 좌표를 지정하게 함.
    """
    global health_region
    print("캘리브레이션 모드 시작: 체력 게이지 영역을 설정합니다.")
    print("마우스를 체력 게이지의 좌측 상단에 올리고 'c' 키를 눌러주세요.")
    # 좌측 상단 좌표 캡처
    while keyboard.read_key() != 'c':
        pass
    top_left = pyautogui.position()
    print("좌측 상단 좌표 기록됨:", top_left)
    time.sleep(0.5)  # 중복 입력 방지

    print("이제 마우스를 체력 게이지의 우측 하단에 올리고 'c' 키를 눌러주세요.")
    # 우측 하단 좌표 캡처
    while keyboard.read_key() != 'c':
        pass
    bottom_right = pyautogui.position()
    print("우측 하단 좌표 기록됨:", bottom_right)
    time.sleep(0.5)

    # 캘리브레이션된 영역 계산 (좌측, 상단, 너비, 높이)
    left = top_left.x
    top = top_left.y
    width = bottom_right.x - top_left.x
    height = bottom_right.y - top_left.y
    health_region = (left, top, width, height)
    print("체력 게이지 영역이 캘리브레이션 되었습니다:", health_region)

def set_potion_key():
    """
    체력 포션 사용을 위한 키를 사용자로부터 입력받는 함수.
    사용자가 아무 키나 누르면 그 키가 체력 포션 키로 지정된다.
    """
    global potion_key
    print("게임 내 체력 포션 키로 사용할 키를 눌러주세요.")
    while True:
        event = keyboard.read_event()
        if event.event_type == keyboard.KEY_DOWN:
            potion_key = event.name
            print("체력 포션 키가 설정되었습니다:", potion_key)
            break

def analyze_health():
    """
    지속적으로 체력 게이지 영역을 캡처하여 빨간색 픽셀의 비율을 분석하는 함수.
    빨간색 비율이 임계값보다 낮을 경우 지정된 키를 눌러 체력 포션을 사용한다.
    """
    global health_region, potion_key, red_threshold
    cooldown = 3  # 포션 사용 후 재사용까지 대기 시간(초)
    last_trigger = time.time() - cooldown

    while True:
        if health_region is None or potion_key is None:
            # 캘리브레이션 혹은 포션키 설정이 완료되지 않은 경우 잠시 대기
            time.sleep(0.5)
            continue

        # 지정된 영역의 스크린샷 캡처
        screenshot = pyautogui.screenshot(region=health_region)
        # PIL 이미지를 OpenCV 형식으로 변환
        frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)

        # 이미지를 HSV 색공간으로 변환하여 빨간색 감지에 유리하게 함
        hsv_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # HSV에서 빨간색을 감지하기 위한 두 범위 설정
        lower_red1 = np.array([0, 70, 50])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([170, 70, 50])
        upper_red2 = np.array([180, 255, 255])
        
        mask1 = cv2.inRange(hsv_frame, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv_frame, lower_red2, upper_red2)
        mask = mask1 + mask2
        
        # 빨간색 픽셀 수와 전체 픽셀 수를 계산하여 빨간색 비율 산출
        red_pixels = cv2.countNonZero(mask)
        total_pixels = frame.shape[0] * frame.shape[1]
        red_percentage = (red_pixels / total_pixels) * 100

        # 디버그 출력 (필요 시 활성화)
        # print("현재 빨간색 비율: {:.2f}%".format(red_percentage))

        # 빨간색 비율이 미리 설정한 임계값보다 낮으면 체력이 낮다고 판단
        if red_percentage < red_threshold and (time.time() - last_trigger) >= cooldown:
            print("낮은 체력이 감지되었습니다 (빨간색 비율: {:.2f}%). 체력 포션 사용!".format(red_percentage))
            pyautogui.press(potion_key)  # 체력 포션 키 입력 시뮬레이션
            last_trigger = time.time()
        time.sleep(0.2)

def main():
    # 각각 별도의 스레드로 캘리브레이션과 체력 분석을 실행하여 동시에 동작하도록 함.
    
    # 1. 체력 게이지 영역 캘리브레이션 스레드 시작
    calibration_thread = threading.Thread(target=calibrate_health_region)
    calibration_thread.daemon = True  # 백그라운드에서 동작하도록 설정
    calibration_thread.start()

    # 2. 체력 포션 키 설정 (메인 스레드에서 실행)
    set_potion_key()
    
    # 3. 체력 상태 분석 스레드 시작
    monitor_thread = threading.Thread(target=analyze_health)
    monitor_thread.daemon = True
    monitor_thread.start()
    
    print("메이플스토리 매크로가 실행 중입니다. 종료하려면 ESC 키를 누르세요.")
    # 메인 스레드는 ESC 키가 눌릴 때까지 대기
    keyboard.wait("esc")
    print("매크로를 종료합니다.")

if __name__ == "__main__":
    main()
