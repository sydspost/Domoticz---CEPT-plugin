Introduction

This Domoticz Plugin gets the hourly energy-prices from www.enever.nl, calculates the cheapest energy price during a given duration, and creates/updates Domoticz Text devices with a datetime string. These Text devices can be used in scripts, for example to trigger a dryer, dishwasher or washmachine to start or your car batteries to charge at cheapest energy prices.

Features:
- Up to 4 devices can be provided with the start of the cheapest energy price during given duration
- Automatically updates energy prices after 16:00 hour (with energy prices next day)

Prerequests
- Python3.13 or higher (probably working with all python3 versions)

Installation
- download this git in the Domoticz plugin directory
- run cd cept
- run pip install -r requirements.txt
- run sudo chown root:root * 
- run sudo chmod 755 plugin.py
- restart domoticz with run /etc/init.d/domoticz.sh restart

Configuration
- Add CEPT plugin on Domoticz/Settings/Hardware tab
- Give it a logical name
- Create a token on wwww.enever.nl/prijzenfeeds, activate it, and copy/paste in the field Token
- Configure ipadress and port of the webhook, defaults to 127.0.0.1:8090
- Choose your EnergySupplier (If your EnergySupplier is not listed, compare your tariffs with one off the listed Energy suppliers at wwww.enever.nl/prijzenfeeds and choose the one which has the same tariffs)
- Add up to 4 devices with the syntax <devicename:duration> for instance "dryer:3" creates a Domoticz Text device with te name "CEPT - dryer" and picks a timeslot off 3 cheapest energy hours. The Text devices are found on the "Other" tab.
- Activate the plugin

Webhook example: http://127.0.0.1:8090?duration=3, returns {"cept": "2026-02-13 23:00:00"}

or: curl -X GET "http://127.0.0.1:8090?mode=battery&chargeDuration=3&dischargeDuration=3&minimumSaving=0.01&maxWaitingTime=4&chargeLoss=0.055&dischargeLoss=0.055", returns:
{
  "profitable": false,
  "charge": null,
  "chargeDuration": 3,
  "discharge": null,
  "dischargeDuration": 3,
  "chargeCost": null,
  "dischargeValue": null,
  "saving": 0,
  "totalSaving": 0,
  "chargeEnergy": null,
  "dischargeEnergy": null,
  "dischargePowerRatio": null,
  "efficiency": 0.893,
  "waitingTime": null
}

<table style="width:100%; border-collapse:collapse; font-size:14px;">
    <thead>
        <tr style="background-color:#f2f2f2;">
            <th style="padding:10px; border:1px solid #ddd; text-align:left;">Parameter</th>
            <th style="padding:10px; border:1px solid #ddd; text-align:left;">Default Value</th>
            <th style="padding:10px; border:1px solid #ddd; text-align:left;">Unit</th>
            <th style="padding:10px; border:1px solid #ddd; text-align:left;">Description</th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td style="padding:10px; border:1px solid #ddd;"><code>chargeDuration</code></td>
            <td style="padding:10px; border:1px solid #ddd;">Required</td>
            <td style="padding:10px; border:1px solid #ddd;">Hours</td>
            <td style="padding:10px; border:1px solid #ddd;">Number of consecutive hours during which the battery is charged. This value is calculated based on the current state of charge (SOC), battery capacity, and charging power.</td>
        </tr>
        <tr style="background-color:#fafafa;">
            <td style="padding:10px; border:1px solid #ddd;"><code>dischargeDuration</code></td>
            <td style="padding:10px; border:1px solid #ddd;">Required</td>
            <td style="padding:10px; border:1px solid #ddd;">Hours</td>
            <td style="padding:10px; border:1px solid #ddd;">Number of consecutive hours during which the battery is discharged. This duration may differ from the charging duration.</td>
        </tr>
        <tr>
            <td style="padding:10px; border:1px solid #ddd;"><code>minimumSaving</code></td>
            <td style="padding:10px; border:1px solid #ddd;">0.01</td>
            <td style="padding:10px; border:1px solid #ddd;">€/kWh</td>
            <td style="padding:10px; border:1px solid #ddd;">Minimum net savings per kWh of electricity purchased. Only charging and discharging cycles that achieve at least this level of savings are selected.</td>
        </tr>
        <tr style="background-color:#fafafa;">
            <td style="padding:10px; border:1px solid #ddd;"><code>maxWaitingTime</code></td>
            <td style="padding:10px; border:1px solid #ddd;">4</td>
            <td style="padding:10px; border:1px solid #ddd;">Hours</td>
            <td style="padding:10px; border:1px solid #ddd;">Maximum allowed waiting time between the end of the charging period and the start of the discharging period.</td>
        </tr>
        <tr>
            <td style="padding:10px; border:1px solid #ddd;"><code>chargeLoss</code></td>
            <td style="padding:10px; border:1px solid #ddd;">0.055</td>
            <td style="padding:10px; border:1px solid #ddd;">Fraction</td>
            <td style="padding:10px; border:1px solid #ddd;">Energy loss during charging. A value of 0.055 represents a 5.5% energy loss and a charging efficiency of 94.5%.</td>
        </tr>
        <tr style="background-color:#fafafa;">
            <td style="padding:10px; border:1px solid #ddd;"><code>dischargeLoss</code></td>
            <td style="padding:10px; border:1px solid #ddd;">0.055</td>
            <td style="padding:10px; border:1px solid #ddd;">Fraction</td>
            <td style="padding:10px; border:1px solid #ddd;">Energy loss during discharging. A value of 0.055 represents a 5.5% energy loss and a discharging efficiency of 94.5%.</td>
        </tr>
    </tbody>
</table>

<h3>1. Explanation of the JSON Fields</h3>

<p>
The <code>getCEPTBattery()</code> function returns a JSON object
containing information about the selected charging and discharging cycle.
The following table describes each field.
</p>

<table>
  <thead>
    <tr>
      <th>Field</th>
      <th>Type</th>
      <th>Unit</th>
      <th>Description</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>profitable</code></td>
      <td>Boolean</td>
      <td>true/false</td>
      <td>Indicates whether a profitable charging and discharging cycle has been found that meets all specified conditions.</td>
    </tr>
    <tr>
      <td><code>charge</code></td>
      <td>String/null</td>
      <td>Date/time</td>
      <td>Start time of the selected charging period, including the time zone.</td>
    </tr>
    <tr>
      <td><code>chargeDuration</code></td>
      <td>Integer</td>
      <td>Hours</td>
      <td>Number of consecutive hours during which the battery should be charged.</td>
    </tr>
    <tr>
      <td><code>discharge</code></td>
      <td>String/null</td>
      <td>Date/time</td>
      <td>Start time of the selected discharging period, including the time zone.</td>
    </tr>
    <tr>
      <td><code>dischargeDuration</code></td>
      <td>Integer</td>
      <td>Hours</td>
      <td>Number of consecutive hours during which the battery should be discharged.</td>
    </tr>
    <tr>
      <td><code>chargeCost</code></td>
      <td>Float/null</td>
      <td>€</td>
      <td>Calculated charging costs, normalized to a charging power of 1 kW.</td>
    </tr>
    <tr>
      <td><code>dischargeValue</code></td>
      <td>Float/null</td>
      <td>€</td>
      <td>Financial value of the energy delivered during the discharging period, accounting for energy losses and normalized to a charging power of 1 kW.</td>
    </tr>
    <tr>
      <td><code>saving</code></td>
      <td>Float</td>
      <td>€/kWh</td>
      <td>Net savings per kWh of electricity purchased, after accounting for charging and discharging losses.</td>
    </tr>
    <tr>
      <td><code>totalSaving</code></td>
      <td>Float</td>
      <td>€</td>
      <td>Total calculated savings based on a charging power of 1 kW.</td>
    </tr>
    <tr>
      <td><code>chargeEnergy</code></td>
      <td>Float/null</td>
      <td>kWh</td>
      <td>Amount of electricity drawn from the grid during the charging period, based on a charging power of 1 kW.</td>
    </tr>
    <tr>
      <td><code>dischargeEnergy</code></td>
      <td>Float/null</td>
      <td>kWh</td>
      <td>Amount of energy available for household consumption after accounting for both charging and discharging losses.</td>
    </tr>
    <tr>
      <td><code>dischargePowerRatio</code></td>
      <td>Float/null</td>
      <td>Ratio</td>
      <td>Ratio between the required discharging power and the charging power.</td>
    </tr>
    <tr>
      <td><code>efficiency</code></td>
      <td>Float</td>
      <td>Ratio</td>
      <td>Overall round-trip efficiency of the charging and discharging cycle.</td>
    </tr>
    <tr>
      <td><code>waitingTime</code></td>
      <td>Float/null</td>
      <td>Hours</td>
      <td>Time between the end of the charging period and the start of the discharging period.</td>
    </tr>
  </tbody>
</table>

Enjoy !
