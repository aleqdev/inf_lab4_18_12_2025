import hcl  # pyhcl
import yaml
import sys

def main():
    try:
        with open('schedule.hcl', 'r', encoding='utf-8') as f:
            data = hcl.load(f)
    except Exception as e:
        sys.stderr.write(f"HCL parse error: {e}\n")
        return

    try:
        yaml_out = yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False)
        with open('schedule.yaml', 'w', encoding='utf-8') as f:
            f.write(yaml_out)
    except Exception as e:
        sys.stderr.write(f"YAML serialize error: {e}\n")

if __name__ == '__main__':
    main()