from yolo_uno import *
from pins import *
from lcd1602 import *
from dht20 import *



import asyncio

class Semaphore:
    def __init__(self, value=1):
        if value < 0:
            raise ValueError("ValueError")
        self.value = value
        self.waiting = [] # List of tokens

    async def acquire(self):
        if self.value > 0:
            self.value -= 1
            return True
        
       
        curr_task = asyncio.current_task() if hasattr(asyncio, 'current_task') else None
        self.waiting.append(curr_task)
        
        # Create an event for waiting
        ev = asyncio.Event()
        async def wait_placeholder():
            await ev.wait()
            
        # Pending loop
        while self.value <= 0:
            await asleep_ms(10) # Wait until token is released
            if curr_task not in self.waiting: 
                break
                
        self.value -= 1
        return True

    def release(self):
        self.value += 1
        if self.waiting:
            # Release a token
            task = self.waiting.pop(0)
 
            
# ======================================================
# SEMAPHORES
# ======================================================

heater_sem = Semaphore(0)
cooler_sem = Semaphore(0)
humidifier_sem = Semaphore(0)
lcd_sem = Semaphore(0)

# ======================================================
# SHARED SENSOR VALUES
# ======================================================


temp_val = [0.0]
humi_val = [0.0]

led_D13 = Pins(D13_PIN)
rgb_led_D3 = RGBLed(D3_PIN, 4)
rgb_led_D5 = RGBLed(D5_PIN, 4)
rgb_led_D7 = RGBLed(D7_PIN, 4)

lcd1602 = LCD1602()
dht20 = DHT20()

async def task_LED_Blinky():
    while True:
        led_D13.toggle()
        await asleep_ms(1000)

async def task_ReadSensor():
    while True:

        temp = await dht20.atemperature()
        humi = await dht20.ahumidity()

        temp_val[0] = temp
        humi_val[0] = humi

        print("Temperature:", round(temp, 1), "°C")
        print("Humidity:", round(humi, 1), "%")

        heater_sem.release()
        cooler_sem.release()
        humidifier_sem.release()
        lcd_sem.release()

        await asleep_ms(5000)

async def task_LCD():
    while True:

        await lcd_sem.acquire()

        lcd1602.clear()

        lcd1602.show("TEMP:", 0, 0)
        lcd1602.show(str(round(temp_val[0], 1)), 0, 6)
        lcd1602.show(chr(0), 0, 11)
        lcd1602.show("C", 0, 12)

        lcd1602.show("HUMI:", 1, 0)
        lcd1602.show(str(round(humi_val[0], 1)), 1, 6)
        lcd1602.show("%", 1, 11)

async def task_Heater():
    while True:

        await heater_sem.acquire()

        temp = temp_val[0]

        rgb_led_D3.show(0, hex_to_rgb("#000000"))

        if temp < 20:
            rgb_led_D3.show(0, hex_to_rgb("#ff0000"))

        elif temp < 28:
            rgb_led_D3.show(0, hex_to_rgb("#ffa500"))

        else:
            rgb_led_D3.show(0, hex_to_rgb("#00ff00"))
    
async def task_Cooler():
    while True:

        await cooler_sem.acquire()

        if temp_val[0] > 28:

            rgb_led_D5.show(0, hex_to_rgb("#00ff00"))

            await asleep_ms(5000)

        rgb_led_D5.show(0, hex_to_rgb("#000000"))
   
async def task_Humidifier():
    while True:

        await humidifier_sem.acquire()

        if humi_val[0] < 40:
        
            rgb_led_D7.show(0, hex_to_rgb("#00ff00"))
            await asleep_ms(5000)
        
            rgb_led_D7.show(0, hex_to_rgb("#ffff00"))
            await asleep_ms(3000)
        
            rgb_led_D7.show(0, hex_to_rgb("#ff0000"))
            await asleep_ms(2000)
            
            rgb_led_D7.show(0, hex_to_rgb("#000000"))
        
        else:
        
            rgb_led_D7.show(0, hex_to_rgb("#000000"))

async def setup():

  print('App started')
  create_task(task_LED_Blinky())
  create_task(task_ReadSensor())
  create_task(task_LCD())
  create_task(task_Heater())
  create_task(task_Cooler())
  create_task(task_Humidifier())

async def main():
  await setup()
  while True:
    await asleep_ms(100)

run_loop(main())