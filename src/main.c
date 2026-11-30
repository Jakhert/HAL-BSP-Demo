#include <zephyr/kernel.h>
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/sys/printk.h>
#include <math.h>

/* Pobranie abstrakcyjnych uchwytow z BSP (Device Tree) */
static const struct gpio_dt_spec led_alarm = GPIO_DT_SPEC_GET(DT_ALIAS(led0), gpios);
static const struct device *const imu_dev  = DEVICE_DT_GET(DT_ALIAS(imu0));
static const struct device *const temp_dev = DEVICE_DT_GET(DT_ALIAS(temp0));

int main(void)
{
    if (!gpio_is_ready_dt(&led_alarm)) {
        return -1;
    }
    gpio_pin_configure_dt(&led_alarm, GPIO_OUTPUT_INACTIVE);

    /* Sprawdzenie gotowosci sterownikow zdefiniowanych w BSP */
    bool imu_ok  = device_is_ready(imu_dev);
    bool temp_ok = device_is_ready(temp_dev);

    struct sensor_value accel[3];
    struct sensor_value temp;

    while (1) {
        double ax = 0.0, ay = 0.0, az = 9.81, t_val = 22.0;

        if (imu_ok && sensor_sample_fetch(imu_dev) == 0) {
            sensor_channel_get(imu_dev, SENSOR_CHAN_ACCEL_XYZ, accel);
            ax = sensor_value_to_double(&accel[0]);
            ay = sensor_value_to_double(&accel[1]);
            az = sensor_value_to_double(&accel[2]);
        }

        if (temp_ok && sensor_sample_fetch(temp_dev) == 0) {
            sensor_channel_get(temp_dev, SENSOR_CHAN_AMBIENT_TEMP, &temp);
            t_val = sensor_value_to_double(&temp);
        }

        /* Logika biznesowa (100% niezalezna od plytki): alarm przy przechyle > ~45 st. */
        bool alarm = (fabs(ax) > 6.5 || fabs(ay) > 6.5);
        gpio_pin_set_dt(&led_alarm, alarm ? 1 : 0);

        /* Ramka JSON wysylana do hosta PC z nazwa aktywnego sterownika BSP */
        printk("{\"board\":\"%s\",\"imu_driver\":\"%s\",\"temp_driver\":\"%s\","
               "\"ax\":%.2f,\"ay\":%.2f,\"az\":%.2f,\"temp\":%.2f,\"alarm\":%d}\n",
               CONFIG_BOARD,
               imu_ok ? imu_dev->name : "none",
               temp_ok ? temp_dev->name : "none",
               ax, ay, az, t_val, alarm ? 1 : 0);

        k_msleep(200);
    }
    return 0;
}
