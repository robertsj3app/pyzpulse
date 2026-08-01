'''
Schema definitions and callback path support for PZ Pulse data.

This module contains the abstract base class used by Pulse instances to parse
exported PZ Pulse payloads, along with the built-in DefaultSchema and the
SchemaPath helper used for registering path-based change callbacks.
'''

from abc import ABC, abstractmethod, ABCMeta
from pyzpulse.dataclasses import (
    Info, Encumbrance, Health, Protection, Clothing,
    Weapon, Quickload, BodyTemp, Need, Moodle, 
    Skills, Nutrition
)
from typing import Self, Any
from dacite import from_dict


class SchemaPath:
    '''
    Represents a path into a schema instance for change tracking.
    '''
    
    def __init__(self, parts: tuple[str, ...], schema_type: type | None = None):
        self.parts = parts
        self.schema_type = schema_type

    def __getattr__(self, attr: str) -> 'SchemaPath':
        return SchemaPath(self.parts + (attr,), self.schema_type)

    def resolve(self, schema: Any) -> Any:
        value = schema
        for part in self.parts:
            value = getattr(value, part)
        return value

    def __repr__(self) -> str:
        return '.'.join(self.parts)


class PZPulseSchemaMeta(ABCMeta):
    '''
    Metaclass that allows schema classes to expose attribute paths via attribute access.
    '''
    
    def __getattr__(cls, name: str) -> SchemaPath:
        if name.startswith('__'):
            raise AttributeError(name)
        return SchemaPath((name,), cls)


class PZPulseSchema(ABC, metaclass=PZPulseSchemaMeta):
    '''
    Core schema abstract base class
    Every schema needs an interval at minimum. This is the only common attribute.
    
    Attributes:
        interval (int):
            The interval, in milliseconds, between syncs to the data file
    '''

    interval: int

    @abstractmethod
    def parse_pulse(self:Self, data: dict):
        self.interval = data['interval'] / 1000


class DefaultSchema(PZPulseSchema):
    '''
    The base data schema provided with standard PZ Pulse
    
    Attributes:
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
    '''
    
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
    
    def parse_pulse(self: Self, data: dict):
        self.info = from_dict(data_class=Info, data=data['info'])
        self.encumbrance = from_dict(data_class=Encumbrance, data=data['encumbrance'])
        self.health = from_dict(data_class=Health, data=data['health'])
        self.protection = from_dict(data_class=Protection, data=data['protection'])
        self.clothing = from_dict(data_class=Clothing, data=data['clothing'])
        self.weapon = from_dict(data_class=Weapon, data=data['weapon'])
        self.quickload = from_dict(data_class=Quickload, data=data['quickload'])    
        self.bodytemp = from_dict(data_class=BodyTemp, data=data['bodytemp'])
        self.needs = [from_dict(data_class=Need, data=d) for d in data['needs']]
        self.moodles = [from_dict(data_class=Moodle, data=d) for d in data['moodles']]
        self.skills = Skills.from_dict(data['skills']['order'], data['skills']['groups'])
        super().parse_pulse(data)
        

class NutriSchema(DefaultSchema):
    
    nutrition: Nutrition
    
    def parse_pulse(self, data):
        self.nutrition = from_dict(data_class=Nutrition, data=data['nutrition'])
        return super().parse_pulse(data)