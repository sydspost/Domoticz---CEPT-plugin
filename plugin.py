#!/usr/bin/python3 
#
# Cheapest Energy Price Time 
#
# Author : Syds Post
# Version: 1.3.0
# Date   : 13-2-2026
# Version History
# 1.0.0 Initial version
# 1.1.0 Added webhook, f.e. call http://localhost:8090?duration=3
# 1.1.1 Updated energy suppliers
# 1.2.0 Added max price during given duration to webservice, solved crash after restart
# 1.3.0 Added webservice getCEPTBattery() for multiple charge and discharge periods
#
"""
<plugin key="CEPT" name="CEPT" author="Syds Post" version="1.3.0" wikilink="" externallink="https://www.sydspost.nl/index.php/2025/12/28/cheapest-energy-prices-today/">
    <description>
        <h2>CEPT</h2><br/>
        This plugin determines cheapest energy prices during given duration within the next 24 hours and creates/update tekst devices which can be used to trigger other devices<br/>
        <h3>Features</h3>
        <ul style="list-style-type:square">
            <li>Up to 4 devices can be provided with the start of het cheapest energy price during given duration</li>
            <li>Such a device can be used in scripts to start another device at the cheapest energy rate</li>
        </ul>
        <h3>Devices</h3>
        <ul style="list-style-type:square">
            <li></li>
        </ul>
        <h3>Configuration</h3>
        <ul style="list-style-type:square">
            <li>Create a token on www.enever.nl/prijzenfeeds, activate it and fill in below</li>
            <li>Choose one off the options for the tariffs off your energy supplier, more info on http://www.enever.nl/prijzenfeeds</li>
            <li>Add the name and duration of a device in the format &lt;devicename:duration&gt; eg "droger:3, duration in hours"</li>
        </ul>
    </description>
    <params>
        <param field="Address" label="IP Address" width="200px" required="true" default="127.0.0.1"/>
        <param field="Port" label="Port" width="30px" required="true" default="8090"/>
        <param field="Mode1" label="Token" width="150px" required="true"/>
        <param field="Mode2" label="EnergySupplier" width="150px">
            <options>
                <option label="prijs" value="prijs"/>
                <option label="ANWB" value="prijsANWB"/>
                <option label="Budget Energie" value="prijsBE"/>
                <option label="Coolblue Energie" value="prijsCB"/>
                <option label="Energiedirect" value="prijsED"/>
                <option label="EasyEnergy" value="prijsEE"/>
                <option label="Energiek" value="prijsEG"/>
                <option label="Eneco" value="prijsEN"/>
                <option label="Essent" value="prijsES"/>
                <option label="NextEnergy" value="prijsNE"/>
                <option label="Energie van Ons" value="prijsEVO"/>
                <option label="Energy Zero" value="prijsEZ"/>
                <option label="Frank Energy" value="prijsFR"/>
                <option label="Groenestroom lokaal" value="prijsGSL"/>
                <option label="Hegg Energy" value="prijsHE"/>
                <option label="Inova Energy" value="prijsIN"/>
                <option label="Mijndomein Energie" value="prijsMDE"/>
                <option label="Pure Energy" value="prijsPE"/>
                <option label="Quatt" value="prijsQU"/>
                <option label="SamSam" value="prijsSS"/>
                <option label="Tibber" value="prijsTI"/>
                <option label="Vandebron" value="prijsVDB"/>
                <option label="Vattenfall" value="prijsVF"/>
                <option label="Vrij op naam" value="prijsVON"/>
                <option label="Wout Energie" value="prijsWE"/>
                <option label="Zonneplan" value="prijsZP"/>
            </options>
        </param>
        <param field="Mode3" label="Device1" width="150px"/>
        <param field="Mode4" label="Device2" width="150px"/>
        <param field="Mode5" label="Device3" width="150px"/>
        <param field="Mode6" label="Device4" width="150px"/>
    </params>
</plugin>
"""

import Domoticz as Domoticz
import json
import requests
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import time
import threading
import webhook_listener

class BasePlugin:

    def __init__(self):
        return

    def onStart(self):
        Domoticz.Log("CEPT plugin started")

        self.Enever_token=Parameters["Mode1"]
        self.urlEnergyToday="https://enever.nl/apiv3/stroomprijs_vandaag.php?token="
        self.urlEnergyTomorrow="https://enever.nl/apiv3/stroomprijs_morgen.php?token="
        self.EnergySupplier=Parameters["Mode2"]
        self.CEPTdevices=[]
        self.durationList=[]
        self.maxRuns=120 # 120 at heartbeat #30, runs once a hour
        self.runCounter=0
        self.EnergyList=[]
        self.refreshEneverData=False

        # Setup webhook
        self.webhooks = webhook_listener.Listener(host=Parameters["Address"], port=int(Parameters["Port"]), handlers={"GET": self.process_get_request})
        self.webhooks.start()
        Domoticz.Log("Webhook started on " + Parameters["Address"] + ":" + Parameters["Port"])
        
        # Set initial heartbeat 
        Domoticz.Heartbeat(30)

        # Create icons if not existing
        if 'CEPT' not in Images:
            try:
                Domoticz.Image(Filename='images.zip').Create()
            except:
                Domoticz.Log('Could not upload icons, images.zip not found in plugin file folder')
        
        # Getting CEPT-devices, create Devices if not exists yet
        # Make list of Parameters 3 - 6
        for i in range(3,7):
            if Parameters["Mode"+str(i)]:
                self.CEPTdevices.append(Parameters["Mode"+str(i)].split(":")[0])
                self.durationList.append(Parameters["Mode"+str(i)].split(":")[1])

        if self.CEPTdevices:
            for deviceName in self.CEPTdevices:
                deviceFound = False
                for Device in Devices:
                    if ((deviceName == Devices[Device].DeviceID)):
                        deviceFound = True
    
                if deviceFound == False:
                    Domoticz.Device(Name=deviceName, DeviceID=deviceName, TypeName="General", Unit=len(Devices)+1, Type=243, Subtype=19, Switchtype=0, Image=Images["cept"].ID, Used=1).Create()
                    Domoticz.Log("CEPT-device '"+ deviceName +"', device was not found, created.")

        # Load initial data from Enever.nl
        self.getEneverData()
 
        # Create/Start update thread
        self.updateThread = threading.Thread(name="CEPTUpdateThread", target=BasePlugin.handleThread, args=(self,))
        self.updateThread.start()

    def onStop(self):
        Domoticz.Log("CEPT plugin stopping")

        # Stop webhook listener
        try:
            self.webhooks.stop()
        except Exception as e:
            Domoticz.Error("Error stopping webhook: " + str(e))

        # Wait for update thread to finish
        if hasattr(self, "updateThread"):
            if self.updateThread.is_alive():
                self.updateThread.join(timeout=10)

                if self.updateThread.is_alive():
                    Domoticz.Error(
                        "CEPT update thread did not stop within 10 seconds"
                    )

        Domoticz.Log("CEPT plugin stopped")

    def onConnect(self, Connection, Status, Description):
        Domoticz.Log("onConnect called")

    def onMessage(self, Connection, Data):
        Domoticz.Log("onMessage called")

    def onCommand(self, DeviceID, Unit, Command, Level, Color):
        Domoticz.Log("onCommand called")

    def onNotification(self, Name, Subject, Text, Status, Priority, Sound, ImageFile):
        Domoticz.Log("onNotification called")

    def onDisconnect(self, Connection):
        Domoticz.Log("onDisconnect called")

    def onHeartbeat(self):
        Domoticz.Log("onHeartbeat called time="+str(time.time()))
        self.runCounter+=1

        if self.runCounter < self.maxRuns:
            return False

        self.runCounter=0

        if hasattr(self, "updateThread") and self.updateThread.is_alive():
            Domoticz.Log("CEPT update thread still running, skipping")
            return

        # Create/Start update thread
        self.updateThread = threading.Thread(name="CEPTUpdateThread", target=BasePlugin.handleThread, args=(self,))
        self.updateThread.start()
        Domoticz.Log("handleThread restarted")

    def handleThread(self):
        # Domoticz.Log("handleThread called time="+str(time.time()))

        # Retrieve new data from enever.nl website after 16:00 hour and 0:00 hour
        if (datetime.now().time() >= datetime.strptime("16:00","%H:%M").time()) and \
           (datetime.now().time() <= datetime.strptime("17:00","%H:%M").time()) and \
           not self.refreshEneverData:
            self.refreshEneverData=True
        elif (datetime.now().time() >= datetime.strptime("00:00","%H:%M").time()) and \
             (datetime.now().time() <= datetime.strptime("01:00","%H:%M").time()) and \
             not self.refreshEneverData:
            self.refreshEneverData=True

        if self.refreshEneverData:
            if self.getEneverData():
                Domoticz.Log("Got new data from Enever.nl")
            else:
                Domoticz.Error("Could not refresh Enever data")

        # Update CEPT devices
        for deviceName in self.CEPTdevices:
            for Device in Devices:
                if (deviceName == Devices[Device].DeviceID):
                    CEPT=self.getCEPT(int(self.durationList[self.CEPTdevices.index(deviceName)]))["min"]
                    Devices[Device].Update(nValue=0, sValue=CEPT, TimedOut=False)
                    Domoticz.Log("Handlethread:CEPT '"+ deviceName +"', device updated to: "+CEPT)

    def getEneverData(self):
        try:
            EnergyToday = requests.get(
                self.urlEnergyToday + self.Enever_token +
                "&price=" + self.EnergySupplier,
                timeout=10
            )

            EnergyTomorrow = requests.get(
                self.urlEnergyTomorrow + self.Enever_token +
                "&price=" + self.EnergySupplier,
                timeout=10
            )

            EnergyToday.raise_for_status()
            EnergyTomorrow.raise_for_status()

            todayData = EnergyToday.json()
            tomorrowData = EnergyTomorrow.json()

            if not isinstance(todayData.get("data"), list):
                raise ValueError(
                    "Enever today: " + str(todayData.get("data"))
                )

            if not isinstance(tomorrowData.get("data"), list):
                raise ValueError(
                    "Enever tomorrow: " + str(tomorrowData.get("data"))
                )

            energyList = (
                todayData["data"] + tomorrowData["data"]
            )

            if not energyList:
                raise ValueError("Enever returned an empty energy list")

            self.EnergyList = energyList
            self.refreshEneverData = False

            Domoticz.Log(
                "Enever data refreshed: " +
                str(len(self.EnergyList)) + " records"
            )

            return True

        except Exception as e:
            Domoticz.Error("Enever error: " + str(e))
            return False

    def getCEPT(self, duration):
        now = datetime.now(timezone.utc)
        end = now + timedelta(hours=24)

        minEnergy = float("inf")
        maxEnergy = float("-inf")

        minTime = None
        maxTime = None
        minIndex = None

        if duration < 1:
            raise ValueError("Duration must be at least 1 hour")

        # Step 1: Find cheapest time block
        for i in range(len(self.EnergyList) - duration + 1):

            startTime = datetime.strptime(
                self.EnergyList[i]["datum"],
                "%Y-%m-%dT%H:%M:%S%z"
            ).astimezone(timezone.utc)

            if startTime < now:
                continue

            if startTime + timedelta(hours=duration) > end:
                continue

            totalEnergy = sum(
                float(self.EnergyList[j][self.EnergySupplier])
                for j in range(i, i + duration)
            )

            if totalEnergy < minEnergy:
                minEnergy = totalEnergy
                minTime = startTime
                minIndex = i

        if minIndex is None:
            raise ValueError("No valid minimum price period found")

        # Step 2: Find most expensive block AFTER minimum block
        for i in range(minIndex + duration,
                       len(self.EnergyList) - duration + 1):

            startTime = datetime.strptime(
                self.EnergyList[i]["datum"],
                "%Y-%m-%dT%H:%M:%S%z"
            ).astimezone(timezone.utc)

            if startTime + timedelta(hours=duration) > end:
                continue

            totalEnergy = sum(
                float(self.EnergyList[j][self.EnergySupplier])
                for j in range(i, i + duration)
            )

            if totalEnergy > maxEnergy:
                maxEnergy = totalEnergy
                maxTime = startTime

        localTZ = ZoneInfo("Europe/Amsterdam")

        return {
            "min": minTime.astimezone(localTZ).isoformat(
                sep=" ", timespec="seconds"
            ),
            "minCost": round(minEnergy, 4),
            "max": maxTime.astimezone(localTZ).isoformat(
                sep=" ", timespec="seconds"
            ) if maxTime else None,
            "maxCost": round(maxEnergy, 4) if maxTime else None
        }

    def getCEPTBattery(
        self,
        chargeDuration,
        dischargeDuration,
        minimumSaving=0.01,
        maxWaitingTime=4,
        chargeLoss=0.10,
        dischargeLoss=0.10
    ):
        now = datetime.now(timezone.utc)
        end = now + timedelta(hours=24)

        # Validate parameters
        if chargeDuration < 1 or dischargeDuration < 1:
            raise ValueError(
                "Charge and discharge duration must be at least 1 hour"
            )

        if minimumSaving < 0:
            raise ValueError("Minimum saving cannot be negative")

        if maxWaitingTime < 0:
            raise ValueError("Maximum waiting time cannot be negative")

        if not (0 <= chargeLoss < 1 and 0 <= dischargeLoss < 1):
            raise ValueError("Loss percentages must be between 0 and 1")

        if not self.EnergyList:
            raise ValueError("No energy price data available")

        efficiency = (1 - chargeLoss) * (1 - dischargeLoss)

        # Normalized calculation using 1 kW charging power
        chargePower = 1.0

        chargeEnergy = chargeDuration * chargePower
        dischargeEnergy = chargeEnergy * efficiency

        # Required constant discharge power in kW
        dischargePower = dischargeEnergy / dischargeDuration

        # Discharging cannot exceed the reference power
        if dischargePower > chargePower:
            raise ValueError(
                "Discharge duration too short for available energy"
            )

        # Create charging periods
        chargePeriods = []

        for i in range(
            len(self.EnergyList) - chargeDuration + 1
        ):

            startTime = datetime.strptime(
                self.EnergyList[i]["datum"],
                "%Y-%m-%dT%H:%M:%S%z"
            ).astimezone(timezone.utc)

            endTime = startTime + timedelta(
                hours=chargeDuration
            )

            if startTime < now or endTime > end:
                continue

            # Cost of charging at 1 kW
            totalCost = sum(
                float(self.EnergyList[j][self.EnergySupplier])
                * chargePower
                for j in range(i, i + chargeDuration)
            )

            chargePeriods.append({
                "start": startTime,
                "end": endTime,
                "cost": totalCost
            })

        # Create discharging periods
        dischargePeriods = []

        for i in range(
            len(self.EnergyList) - dischargeDuration + 1
        ):

            startTime = datetime.strptime(
                self.EnergyList[i]["datum"],
                "%Y-%m-%dT%H:%M:%S%z"
            ).astimezone(timezone.utc)

            endTime = startTime + timedelta(
                hours=dischargeDuration
            )

            if startTime < now or endTime > end:
                continue

            # Value of discharged energy
            totalValue = sum(
                float(self.EnergyList[j][self.EnergySupplier])
                * dischargePower
                for j in range(i, i + dischargeDuration)
            )

            dischargePeriods.append({
                "start": startTime,
                "end": endTime,
                "value": totalValue
            })

        # Find earliest profitable charging period
        for charge in chargePeriods:

            bestDischarge = None
            bestSaving = 0

            for discharge in dischargePeriods:

                waitingTime = (
                    discharge["start"] - charge["end"]
                ).total_seconds() / 3600

                # No overlapping periods
                if waitingTime < 0:
                    continue

                # Maximum waiting time
                if waitingTime > maxWaitingTime:
                    continue

                # Total financial saving
                totalSaving = (
                    discharge["value"] - charge["cost"]
                )

                # Saving per purchased kWh
                savingPerKWh = totalSaving / chargeEnergy

                if (
                    savingPerKWh >= minimumSaving
                    and totalSaving > bestSaving
                ):
                    bestSaving = totalSaving
                    bestDischarge = discharge

            # Return earliest profitable charging period
            if bestDischarge is not None:

                localTZ = ZoneInfo("Europe/Amsterdam")

                waitingTime = (
                    bestDischarge["start"] - charge["end"]
                ).total_seconds() / 3600

                return {
                    "profitable": True,

                    "charge": charge["start"].astimezone(
                        localTZ
                    ).isoformat(
                        sep=" ",
                        timespec="seconds"
                    ),

                    "chargeDuration": chargeDuration,

                    "discharge": bestDischarge["start"].astimezone(
                        localTZ
                    ).isoformat(
                        sep=" ",
                        timespec="seconds"
                    ),

                    "dischargeDuration": dischargeDuration,

                    "chargeCost": round(
                        charge["cost"], 4
                    ),

                    "dischargeValue": round(
                        bestDischarge["value"], 4
                    ),

                    "saving": round(
                        bestSaving / chargeEnergy, 4
                    ),

                    "totalSaving": round(
                        bestSaving, 4
                    ),

                    "chargeEnergy": round(
                        chargeEnergy, 4
                    ),

                    "dischargeEnergy": round(
                        dischargeEnergy, 4
                    ),

                    "dischargePowerRatio": round(
                        dischargePower / chargePower, 4
                    ),

                    "efficiency": round(
                        efficiency, 4
                    ),

                    "waitingTime": round(
                        waitingTime, 2
                    )
                }

        # No profitable combination
        return {
            "profitable": False,
            "charge": None,
            "chargeDuration": chargeDuration,
            "discharge": None,
            "dischargeDuration": dischargeDuration,
            "chargeCost": None,
            "dischargeValue": None,
            "saving": 0,
            "totalSaving": 0,
            "chargeEnergy": None,
            "dischargeEnergy": None,
            "dischargePowerRatio": None,
            "efficiency": round(efficiency, 4),
            "waitingTime": None
        }

    def process_get_request(self, request, *args, **kwargs):
        try:
            mode = kwargs.get("mode", "normal")

            if mode == "battery":

                # Backward compatibility with duration
                duration = int(
                    kwargs.get("duration", 1)
                )

                chargeDuration = int(
                    kwargs.get("chargeDuration", duration)
                )

                dischargeDuration = int(
                    kwargs.get("dischargeDuration", duration)
                )

                minimumSaving = float(
                    kwargs.get("minimumSaving", 0.01)
                )

                maxWaitingTime = float(
                    kwargs.get("maxWaitingTime", 4)
                )

                chargeLoss = float(
                    kwargs.get("chargeLoss", 0.055)
                )

                dischargeLoss = float(
                    kwargs.get("dischargeLoss", 0.055)
                )

                result = self.getCEPTBattery(
                    chargeDuration,
                    dischargeDuration,
                    minimumSaving=minimumSaving,
                    maxWaitingTime=maxWaitingTime,
                    chargeLoss=chargeLoss,
                    dischargeLoss=dischargeLoss
                )

            else:

                duration = int(
                    kwargs.get("duration", 1)
                )

                result = self.getCEPT(duration)

            return json.dumps(result)

        except (ValueError, TypeError, KeyError, IndexError) as e:

            Domoticz.Error(
                "CEPT webhook error: " + str(e)
            )

            return json.dumps({
                "error": str(e)
            })

global _plugin
_plugin = BasePlugin()

def onStart():
    global _plugin
    _plugin.onStart()

def onStop():
    global _plugin
    _plugin.onStop()

def onConnect(Connection, Status, Description):
    global _plugin
    _plugin.onConnect(Connection, Status, Description)

def onMessage(Connection, Data):
    global _plugin
    _plugin.onMessage(Connection, Data)

def onCommand(DeviceID, Unit, Command, Level, Color):
    global _plugin
    _plugin.onCommand(DeviceID, Unit, Command, Level, Color)

def onNotification(Name, Subject, Text, Status, Priority, Sound, ImageFile):
    global _plugin
    _plugin.onNotification(Name, Subject, Text, Status, Priority, Sound, ImageFile)

def onDisconnect(Connection):
    global _plugin
    _plugin.onDisconnect(Connection)

def onHeartbeat():
    global _plugin
    _plugin.onHeartbeat()
