# -*- coding: utf-8 -*-

import pywikibot
import re
import time

def count_votes_between_sections(text, section_title, next_section_regex):
    pattern = rf"{re.escape(section_title)}(.+?)(?:{next_section_regex}|$)"
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    if not match:
        print(f"Check {section_title}/{next_section_regex}")
        return 0
    block = match.group(1)
    lines = [line for line in block.split('\n') if line.strip().startswith('#')]
    votes = [
        line for line in lines
        if re.search(r'(User:|用户:|使用者:|U:|u:|UT:|使用者討論:|~~~~|\[\[U:|\[\[UT:)', line, flags=re.IGNORECASE) # Is this really graceful??
    ]
    return len(votes)

def update_template(text, support_count, oppose_count, new_neutral):
    def repl(m):
        params = m.group(1)
        params = re.sub(r'\|\s*支持\s*=\s*\d+', f'|支持={support_count}', params)
        params = re.sub(r'\|\s*反对\s*=\s*\d+', f'|反对={oppose_count}', params)
        params = re.sub(r'\|\s*排除\s*=\s*\d+', f'|排除={new_neutral}', params)
        return '{{仲裁动议备忘录/auto' + params + '}}'
    return re.sub(r'{{仲裁动议备忘录/auto([^}]*)}}', repl, text, flags=re.DOTALL)

def process_vote_block(block):
    support_count = count_votes_between_sections(block, "'''支持'''", "'''反對'''")
    oppose_count = count_votes_between_sections(block, "'''反對'''", "'''中立'''") # 每日繁简遗留问题
    neutral_count = count_votes_between_sections(block, "'''中立'''", "<!-- 投票区结束 -->")
    new_block = update_template(block, support_count, oppose_count, neutral_count)
    return new_block

def main():
    pagelist = [
        'Wikipedia:仲裁/請求/動議',
        'Wikipedia:仲裁/請求/執行及復議',
        'Wikipedia:仲裁/請求/案件',
    ]
    site = pywikibot.Site('zh', 'wikipedia')

    for pagename in pagelist:
        print(f"\n=== {pagename} ===")
        page = pywikibot.Page(site, pagename)

        print("Pulling……")
        last_editor = list(page.revisions(total=1))[0].user
        print(f"{last_editor} edited...")

        print(f"Checking {last_editor}'s groups……")
        user = pywikibot.User(site, last_editor)
        groups = user.groups()
        print(f"{last_editor}'s groups are {groups}")
        if 'arbcom' not in groups:
            print("!arbcom, skipping...")
            continue
        print("arbcom indeed, executing...") # do NOT execute the user :P

        text = page.text
        pattern = r'(<!-- 投票区开始 -->)([\s\S]+?)(<!-- 投票区结束 -->)'
        matches = list(re.finditer(pattern, text))
        new_text = text

        for m in matches:
            start, block, end = m.group(1), m.group(2), m.group(3)
            new_block = process_vote_block(block)
            new_text = new_text.replace(start + block + end, start + new_block + end)
        if new_text != text:
            page.text = new_text
            page.save(summary='自动化动议模板计票')
            print(f'=== {pagename} Saved ===')
        else:
            print(f'=== No Diff at {pagename} ===')

if __name__ == '__main__':
    while True:
        try:
            main()
        except Exception as e:
            print(f"Error: {e}")
        wait_seconds = 300
        for i in range(wait_seconds, 0, -10):
            print(f'--- {i} ---')
            time.sleep(10)