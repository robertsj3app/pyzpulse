import json
import os
import re
import time
from pyzpulse.schema import PZPulseSchema, DefaultSchema, SchemaPath
from threading import Thread, Event
from typing import Self, Optional, Union, Callable, Generic, TypeVar, Any
from pathlib import Path

FileDescriptorOrPath = Union[int, str, bytes, os.PathLike[str], os.PathLike[bytes]]
DEFAULT_PATH = Path.home() / 'Zomboid' / 'Lua' / 'PZ_Pulse' / 'data.txt'

S = TypeVar("S", bound=PZPulseSchema)

class Pulse(Generic[S]):
    '''
    Data monitor daemon that connects to the PZ Pulse backend and keeps attributes in sync with
    the game. Monitors character data. 
    
    Attributes:
        heartbeat (Thread):
            The daemon that performs data file syncs to this object.
    '''
    heartbeat: Thread

    def __init__(self: Self, schema: type[S] = DefaultSchema, filepath: Optional[FileDescriptorOrPath] = DEFAULT_PATH, interval: Optional[int] = None):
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
        self.schema = schema
        self.data = self.schema()
        self._stop_event = Event()
        self._callbacks: list[Callable[[Pulse], None]] = []
        self._change_callbacks: list[tuple[SchemaPath, Callable[[Pulse, Any, Any], None]]] = []
        self.read_pulse(filepath)
        if interval is not None:
            self.data.interval = interval / 1000
        self.heartbeat = self._get_pulse(filepath, self.data.interval)
        self.heartbeat.start()

    def stop(self: Self) -> None:
        '''
        Stop the background heartbeat thread gracefully.
        '''
        self._stop_event.set()
        if self.heartbeat is not None and self.heartbeat.is_alive():
            self.heartbeat.join(timeout=2)

    def on_update(self: Self, func: Callable[['Pulse[S]'], None]):
        '''
        Register func as a callback that fires every time the data file is re-read.
        '''
        self._callbacks.append(func)
        return func

    def on_change(self: Self, path: Union[SchemaPath, str, tuple[str, ...]]):
        '''
        Register a callback that fires only when the specified schema path changes.
        '''
        schema_path = self._coerce_path(path)
        if schema_path.schema_type is not None and schema_path.schema_type is not type(self.data):
            raise TypeError(
                f"Schema path {schema_path} belongs to {schema_path.schema_type.__name__}, "
                f"but Pulse is using {type(self.data).__name__}"
            )

        def decorator(func: Callable[[Self, Any, Any], None]):
            self._change_callbacks.append((schema_path, func))
            return func

        return decorator

    @staticmethod
    def _coerce_path(path: Union[SchemaPath, str, tuple[str, ...]]) -> SchemaPath:
        if isinstance(path, SchemaPath):
            return path
        if isinstance(path, str):
            return SchemaPath((path,))
        if isinstance(path, tuple):
            return SchemaPath(path)
        raise TypeError('path must be a SchemaPath, string, or tuple of strings')
        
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

            missing_value = object()
            old_values = {}
            for schema_path, _ in self._change_callbacks:
                try:
                    old_values[schema_path] = schema_path.resolve(self.data)
                except AttributeError:
                    old_values[schema_path] = missing_value

            self.data.parse_pulse(data)

            for schema_path, func in self._change_callbacks:
                old_value = old_values[schema_path]
                if old_value is missing_value:
                    continue
                try:
                    new_value = schema_path.resolve(self.data)
                except AttributeError:
                    continue
                if old_value != new_value:
                    func(self, old_value, new_value)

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
            while not self._stop_event.is_set():
                try:
                    self.read_pulse(filepath)
                    for func in self._callbacks:
                        func(self)
                except FileNotFoundError:
                    pass
                except Exception:
                    pass
                if self._stop_event.is_set():
                    break
                time.sleep(interval)

        return Thread(target=heartbeat, daemon=True)

    def __str__(self: Self):
        return 'Pulse()'

    def __repr__(self: Self):
        return str(self)

    def __del__(self):
        try:
            self.stop()
        except Exception:
            pass