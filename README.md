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
