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
| `DT_ALIAS(temp0)` | STMicroelectronics **HTS221** (I2C `0x5F`) | Renesas **HS3003** (I2C `0x44`) 


### Różnice w warstwie BSP (Device Tree): Rev. 1 vs Rev. 2

Poniższy diff wygenerowanych drzew urządzeń (`zephyr.dts`) pokazuje, jak warstwa **BSP** izoluje kod aplikacji (`src/main.c`) od zmian sprzętowych między rewizjami płytki **Arduino Nano 33 BLE Sense**. Aplikacja nie wymaga żadnej modyfikacji w kodzie źródłowym — odwołuje się wyłącznie do abstrakcyjnych aliasów (`imu0`, `temp0`) oraz standardowego wyjścia konsoli.

```diff
--- a/devicetree_rev1.dts
+++ b/devicetree_rev2.dts
@@ chosen {
-       zephyr,console = &uart0;
+       zephyr,console = &cdc_acm_uart0;
 };
 
@@ aliases {
-       accel0 = &lsm9ds1;
-       imu0 = &lsm9ds1;
-       temp0 = &hts221;
+       accel0 = &bmi270;
+       imu0 = &bmi270;
+       temp0 = &hs3003;
 };
 
@@ &i2c1 {
-       lsm9ds1_mag@1e { compatible = "st,lsm9ds1_mag"; reg = <0x1e>; };
-       lsm9ds1@6b     { compatible = "st,lsm9ds1";     reg = <0x6b>; };
-       hts221@5f      { compatible = "st,hts221";      reg = <0x5f>; };
+       bmm150@10      { compatible = "bosch,bmm150";   reg = <0x10>; };
+       bmi270@68      { compatible = "bosch,bmi270";   reg = <0x68>; };
+       hts3003@44     { compatible = "renesas,hs300x"; reg = <0x44>; };
 };
 
@@ &zephyr_udc0 {
+       cdc_acm_uart0: cdc_acm_uart0 {
+               compatible = "zephyr,cdc-acm-uart";
+       };
 };
```

* **Podmiana czujników I²C:** Układy STMicroelectronics (`lsm9ds1`, `hts221`) z Rev. 1 zostały zastąpione układami Bosch (`bmi270`, `bmm150`) oraz Renesas (`hs3003`) w Rev. 2 — jądro Zephyra automatycznie wiąże właściwe sterowniki na podstawie właściwości `compatible`.
* **Przekierowanie konsoli (`zephyr,console`):** W emulacji Renode (Rev. 1) strumień JSON kierowany jest na sprzętowy `&uart0`, natomiast na fizycznej płytce (Rev. 2) na wirtualny port szeregowy USB (`&cdc_acm_uart0`).
