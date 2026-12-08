"""Explicit per-cluster CSV pins; never follow a channel head implicitly."""
import yaml


def subscription(c, path):
    obj = yaml.safe_load(path.read_text())
    override = c.config.get('operator_csvs', {}).get(obj['spec']['name'])
    if override:
        obj['spec']['startingCSV'] = override
    return obj
