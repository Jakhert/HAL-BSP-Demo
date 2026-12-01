## Jak uruchomić demo (krok po kroku)

Repozytorium zawiera gotowe, skompilowane obrazy binarne w katalogu `prebuilt/`, dzięki czemu prezentację można uruchomić bez konieczności instalacji pełnego środowiska budowania Zephyr SDK.

### Wymagania wstępne
* **Python 3.x** wraz z bibliotekami do wizualizacji i komunikacji szeregowej:
  ```bash
  pip install pyserial matplotlib
  ```
* **Renode** (zalecana wersja `1.17.1` lub nowsza) dodany do zmiennej środowiskowej `PATH` (lub uruchamiany z katalogu instalacji).
* *(Opcjonalnie)* Fizyczna płytka **Arduino Nano 33 BLE Sense Rev. 2** oraz kabel USB do demonstracji przełączenia na rzeczywisty sprzęt.

---

### Krok 1: Emulacja Arduino Nano 33 BLE Sense Rev. 1 (Renode)

1. Upewnij się, że fizyczna płytka Arduino jest odłączona od portu USB.
2. W pierwszym oknie terminala (w katalogu głównym repozytorium) uruchom symulator Renode ze skryptem konfigurującym wirtualny mikrokontroler nRF52840 i czujniki z rewizji 1 (`LSM9DS1`, `HTS221`):
   ```bash
   renode prebuilt/run_rev1.resc
   ```
   *(Jeśli `renode` nie jest w zmiennej `PATH`, wywołaj plik wykonywalny z katalogu instalacji, podając jako argument `prebuilt/run_rev1.resc`).*

---

### Krok 2: Uruchomienie dashboardu telemetrii (Hot-Swap)

1. W drugim oknie terminala (w katalogu głównym repozytorium) uruchom aplikację odbierającą ramki JSON i kreślącą wykresy na żywo:
   ```bash
   python pc_dashboard/telemetry_ui.py
   ```
   *(W systemie Windows można użyć również polecenia `py pc_dashboard/telemetry_ui.py`).*
2. Dashboard automatycznie połączy się z symulatorem przez gniazdo `TCP:3456`. W lewym górnym rogu okna pojawi się status **`[RENODE SIM]`**, a na wykresie zaczną płynąć syntetyczne przebiegi sinusoidalne.

---

### Krok 3: Przełączenie na fizyczną płytkę Rev. 2 (Hot-Swap)

1. Podłącz płytkę **Arduino Nano 33 BLE Sense Rev. 2** do komputera kablem USB (pozostawiając uruchomiony wykres oraz Renode).
2. *(Opcjonalnie — wgranie wsadu na żywo)* Jeśli płytka nie ma jeszcze wgranego obrazu `prebuilt/firmware_rev2.bin`, przełącz ją w tryb bootloadera (otwarcie i zamknięcie portu COM z prędkością `1200 bps` lub dwukrotne naciśnięcie przycisku `RESET` na płytce) i wgraj binarkę przy pomocy dołączonego narzędzia `bossac`:
   ```powershell
   $cur = (Get-CimInstance Win32_SerialPort | Where-Object { $_.PNPDeviceID -match "2FE3|2341" } | Select-Object -First 1 -ExpandProperty DeviceID)
   $p = New-Object System.IO.Ports.SerialPort $cur, 1200; $p.Open(); $p.Close(); Start-Sleep -Seconds 2
   $boot = (Get-CimInstance Win32_SerialPort | Where-Object { $_.PNPDeviceID -match "2341" } | Select-Object -First 1 -ExpandProperty DeviceID)
   .\tools\bossac.exe -d --port=$boot -U -i -e -w -v prebuilt\firmware_rev2.bin -R
   ```
3. Po uruchomieniu firmware'u dashboard **automatycznie wykryje wirtualny port USB CDC (`VID_2FE3`)** i przełączy źródło danych z `[RENODE SIM]` na **`[USB HW: COMx]`**.
4. Na wykresie pojawią się rzeczywiste odczyty z czujników **Bosch BMI270** (przyspieszenie ziemskie `Accel Z ≈ 9.81 m/s^2` w spoczynku) oraz **Renesas HS3003** (temperatura otoczenia). Przechylenie płytki o ponad ~45° zapali wbudowaną diodę LED i aktywuje status **`ALARM PRZECHYLU!`**.
## Dowód izolacji sprzętu (Device Tree Diff: Rev. 1 vs Rev. 2)

Poniższe porównanie scalonych drzew urządzeń (`zephyr.dts`) wygenerowanych podczas kompilacji pokazuje, w jaki sposób warstwa **BSP** przepina aliasy używane przez aplikację (`imu0`, `temp0`) bez modyfikacji kodu w `src/main.c`:

```diff
--- prebuilt/devicetree_rev1.dts
+++ prebuilt/devicetree_rev2.dts
@@ Aliasy BSP (uzywane w src/main.c) @@
- imu0 = &lsm9ds1;   /* boards/arduino_nano_33_ble_nrf52840_sense.overlay */
- temp0 = &hts221;   /* boards/arduino_nano_33_ble_nrf52840_sense.overlay */
+ imu0 = &bmi270;    /* boards/arduino_nano_33_ble_nrf52840_sense_rev2.overlay */
+ temp0 = &hs3003;   /* boards/arduino_nano_33_ble_nrf52840_sense_rev2.overlay */

@@ Wezly sprzetowe na magistrali I2C (@40004000) @@
- lsm9ds1: lsm9ds1@6b { compatible = "st,lsm9ds1"; };
- hts221: hts221@5f   { compatible = "st,hts221"; };
+ bmi270: bmi270@68   { compatible = "bosch,bmi270"; };
+ hs3003: hts3003@44  { compatible = "renesas,hs3003"; };
```

| Alias w kodzie C (`main.c`) | Arduino Nano 33 BLE Sense **Rev. 1** | Arduino Nano 33 BLE Sense **Rev. 2** |
| :--- | :--- | :--- |
| `DT_ALIAS(imu0)` | STMicroelectronics **LSM9DS1** (I2C `0x6B`) | Bosch **BMI270** (I2C `0x68`) |
| `DT_ALIAS(temp0)` | STMicroelectronics **HTS221** (I2C `0x5F`) | Renesas **HS3003** (I2C `0x44`) |
