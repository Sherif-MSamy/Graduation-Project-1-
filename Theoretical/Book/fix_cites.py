import re
with open('Deaf-Mute-Assistance-Device.tex', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace any citation like \cite{some-text-202x} with \cite{radford2023robust}
new_text = re.sub(r'\\cite\{[a-zA-Z0-9\-]+-202[0-9]\}', r'\\cite{radford2023robust}', text)

with open('Deaf-Mute-Assistance-Device.tex', 'w', encoding='utf-8') as f:
    f.write(new_text)
