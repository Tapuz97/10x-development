"""Check the portable root manifest against the Agent Plugins schema."""
import json
from urllib.request import urlopen
from jsonschema import Draft202012Validator
from sync import read

data = read('plugin.json')
url = 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json'
assert data['$schema'] == url
with urlopen(url, timeout=30) as response:
    Draft202012Validator(json.load(response)).validate(data)
print('Agent Plugins 1.0 schema passed')
