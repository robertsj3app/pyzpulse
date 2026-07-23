

import json
import os
import re
import time
from pyzpulse.dataclasses import (
    Info, Encumbrance, Health, Protection, Clothing,
    Weapon, Quickload, BodyTemp, Need, Moodle, 
    Skills, Nutrition
)
from threading import Thread
from dacite import from_dict
from typing import Self, Optional, Union
from pathlib import Path

FileDescriptorOrPath = Union[int, str, bytes, os.PathLike[str], os.PathLike[bytes]]
DEFAULT_PATH = Path.home() / 'Zomboid' / 'Lua' / 'PZ_Pulse' / 'data.js'
    
class CharacterPulse:
    '''
    Data monitor daemon that connects to the PZ Pulse backend and keeps attributes in sync with
    the game. Monitors character data. 
    
    Attributes:
        interval (int):
            The interval, in milliseconds, between syncs to the data file
        info (Info):
            Base information about the character, such as sex, name, weight, traits, etc.
        encumbrance (Encumbrance):
            Information about the character's current load, max capacity, and overload status.
        health (Health):
            Information about the character's health status, both overall and broken down by part.
        protection (Protection):
            Information about the character's armor status, both overall and broken down by part.
        clothing (Clothing):
            Information about the character's currently worn clothing items.
        weapon (Weapon):
            Information about the character's currently equipped weapon(s).
        quickload (Quickload):
            Information about the character's hotbar.
        bodytemp (BodyTemp):
            Information about the character's temperature and insulation, both overall and broken down by part.
        needs (list[Need]):
            Information about the character's various stats.
        moodles (list[Moodle]):
            Information about the character's moodle status.
        skills (Skills):
            Information about the character's skill progression.
        nutrition (Nutrition):
            Information about the character's calories, fat, protein, and carbs.
        heartbeat (Thread):
            The daemon that performs data file syncs to this object.
    '''

    interval: int
    info: Info
    encumbrance: Encumbrance
    health: Health
    protection: Protection
    clothing: Clothing
    weapon: Weapon
    quickload: Quickload
    bodytemp: BodyTemp
    needs: list[Need]
    moodles: list[Moodle]
    skills: Skills
    nutrition: Nutrition
    heartbeat: Thread

    def __init__(self: Self, filepath: Optional[FileDescriptorOrPath] = DEFAULT_PATH, interval: Optional[int] = None):
        '''
        Data monitor daemon that connects to the PZ Pulse backend and keeps attributes in sync with
        the game. Monitors character data. 
        
        Args:
            filepath (Optional[FileDescriptorOrPath]):
                File path to the PZ Pulse data.json. Uses the default path if not provided (`C:/Users/USERNAME/Zomboid/Lua/PZ_Pulse/data.json`)
            interval (Optional[int]):
                The interval, in milliseconds, between syncs to the data file. The data file provides an interval that is set from the mod settings
                menu in-game, so that is used if a custom interval is not specified.
        '''
        self.read_pulse(filepath)
        if interval is not None:
            self.interval = interval / 1000
        self.heartbeat = self._get_pulse(filepath, self.interval)
        self.heartbeat.start()
        
    @staticmethod
    def _parse_pulse(data: dict) -> tuple[
            int, Info, Encumbrance, Health, Protection, Clothing, Weapon, Quickload, BodyTemp,
            list[Need], list[Moodle], Skills, Nutrition
        ]:
        '''
        Reads the PZ Pulse data format and parses it into strongly typed dataclasses.
        
        Args:
            data (dict): 
                dictionary object extracted from PZ Pulse data.json file.
            
        Returns:
            out (tuple): 
                A tuple of dataclasses corresponding to the various character stats.
        '''
        interval = data['interval'] / 1000 # We use time.sleep which is seconds, PZ Pulse uses milliseconds
        info = from_dict(data_class=Info, data=data['info'])
        encumbrance = from_dict(data_class=Encumbrance, data=data['encumbrance'])
        health = from_dict(data_class=Health, data=data['health'])
        protection = from_dict(data_class=Protection, data=data['protection'])
        clothing = from_dict(data_class=Clothing, data=data['clothing'])
        weapon = from_dict(data_class=Weapon, data=data['weapon'])
        quickload = from_dict(data_class=Quickload, data=data['quickload'])    
        bodytemp = from_dict(data_class=BodyTemp, data=data['bodytemp'])
        needs = [from_dict(data_class=Need, data=d) for d in data['needs']]
        moodles = [from_dict(data_class=Moodle, data=d) for d in data['moodles']]
        skills = Skills.from_dict(data['skills']['order'], data['skills']['groups'])
        nutrition = from_dict(data_class=Nutrition, data=data['nutrition'])
            
        return (
            interval,
            info,
            encumbrance,
            health,
            protection,
            clothing,
            weapon,
            quickload,
            bodytemp,
            needs,
            moodles,
            skills,
            nutrition
        )
        
    def read_pulse(self: Self, filepath: FileDescriptorOrPath):
        '''
        Loads and parses the PZ Pulse export file, whether it is a JSON payload or a
        browser script containing window.PZ_DATA.
        Updates instance attributes with the new data.

        Args:
            filepath (str):
                The file path that PZ Pulse is configured to write its data to.

        Returns:
            None
        '''
        try:
            with open(filepath, 'r', encoding='utf-8') as file:
                content = file.read()

            if 'window.PZ_DATA' in content:
                match = re.search(r'window\.PZ_DATA\s*=\s*(\{.*?\})\s*;', content, re.S)
                if match is None:
                    raise ValueError('Could not locate window.PZ_DATA in the supplied script file.')
                data = json.loads(match.group(1))
            else:
                data = json.loads(content)

            (
                self.interval,
                self.info,
                self.encumbrance,
                self.health,
                self.protection,
                self.clothing,
                self.weapon,
                self.quickload,
                self.bodytemp,
                self.needs,
                self.moodles,
                self.skills,
                self.nutrition
            ) = self._parse_pulse(data)
        except Exception as e:
            raise

    def _get_pulse(self: Self, filepath: FileDescriptorOrPath, interval: int):
        """
        Returns a daemon Thread configured to read the PZ Pulse data.js at regular intervals.

        Args:
            filepath (str): 
                The path to the JS file containing pulse data.
            interval (int): 
                The time interval (in seconds) between reads.
                
        Returns:
            heartbeat (Thread):
                The file reader daemon.
        """
        def heartbeat():
            while True:
                self.read_pulse(filepath)
                time.sleep(interval)

        return Thread(target=heartbeat, daemon=True)

    def __str__(self: Self):
        return 'CharacterPulse()'

    def __repr__(self: Self):
        return str(self)