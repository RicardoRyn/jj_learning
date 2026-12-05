#! /usr/bin/env python3
# -*- coding: utf-8 -*-
"""
csv2appledict.py - 把 ECDICT 的 csv 转成 Apple Dictionary Development Kit 的源 xml。

用法:
    python3 csv2appledict.py ecdict.csv -o ECDICT.xml
    python3 csv2appledict.py ecdict.csv -o ECDICT.xml --tag cet4 --limit 3000
    python3 csv2appledict.py ecdict.csv -o ECDICT.xml --no-english

生成的 xml 放进 DDK 工程目录，配合 css / plist / Makefile 用 make 编译成 .dictionary。
"""
import argparse
import csv
import sys
from xml.sax.saxutils import escape, quoteattr

TAG_NAMES = {
    'zk': '中考', 'gk': '高考', 'cet4': '四级', 'cet6': '六级',
    'ky': '考研', 'toefl': '托福', 'ielts': '雅思', 'gre': 'GRE',
}
EXCHANGE_NAMES = {
    'p': '过去式', 'd': '过去分词', 'i': '现在分词', '3': '三单',
    's': '复数', 'r': '比较级', 't': '最高级',
}
# ECDICT 音标里混用的形近字符 -> 真正的 IPA 字符
PHONETIC_FIX = {'ә': 'ə', "'": 'ˈ', ':': 'ː'}


def unescape(text):
    # csv 里 \n \r \\ 是字面转义，与 stardict.py DictCsv.decode 一致
    if not text:
        return ''
    out = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == '\\' and i + 1 < len(text):
            nxt = text[i + 1]
            if nxt == 'n':
                out.append('\n')
            elif nxt == 'r':
                out.append('\r')
            elif nxt == '\\':
                out.append('\\')
            else:
                out.append(c + nxt)
            i += 2
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def clean(text):
    return ''.join(c for c in text if c >= ' ' or c in '\n\t')


def lines_of(text):
    return [ln.strip() for ln in unescape(text).split('\n') if ln.strip()]


def phonetic_html(raw):
    raw = clean(unescape(raw)).strip()
    if not raw:
        return ''
    fixed = ''.join(PHONETIC_FIX.get(c, c) for c in raw)
    if not fixed.startswith(('/', '[')):
        fixed = '/' + fixed + '/'
    return '<div class="phonetic">%s</div>' % escape(fixed)


def exchange_html(raw, word):
    raw = unescape(raw).strip()
    if not raw:
        return ''
    forms = {}
    for part in raw.split('/'):
        if ':' not in part:
            continue
        code, value = part.split(':', 1)
        value = value.strip()
        if value:
            forms[code] = value
    bits = []
    lemma = forms.pop('0', '')
    forms.pop('1', None)
    for code in ('p', 'd', 'i', '3', 's', 'r', 't'):
        if code in forms:
            bits.append('%s %s' % (EXCHANGE_NAMES[code], forms[code]))
    if lemma and lemma.lower() != word.lower():
        bits.append('原型 %s' % lemma)
    if not bits:
        return ''
    return '<div class="forms">%s</div>' % escape(' · '.join(bits))


def meta_html(row):
    bits = []
    tags = [TAG_NAMES[t] for t in unescape(row[7]).split() if t in TAG_NAMES]
    if tags:
        bits.append(' '.join(tags))
    collins = row[5].strip()
    if collins.isdigit() and int(collins) > 0:
        bits.append('柯林斯 ' + '★' * int(collins))
    if row[6].strip() not in ('', '0'):
        bits.append('牛津3000')
    frq, bnc = row[9].strip(), row[8].strip()
    if frq not in ('', '0') or bnc not in ('', '0'):
        bits.append('词频 %s/%s' % (frq or '-', bnc or '-'))
    if not bits:
        return ''
    return '<div class="meta">%s</div>' % escape(' · '.join(bits))


def entry_xml(row, lineno, with_english):
    word = clean(unescape(row[0])).strip()
    if not word:
        return None
    translation = lines_of(row[3])
    definition = lines_of(row[2])
    if not translation and not definition:
        return None
    body = ['<h1>%s</h1>' % escape(word)]
    ph = phonetic_html(row[1])
    if ph:
        body.append(ph)
    for ln in translation:
        body.append('<div class="trans">%s</div>' % escape(ln))
    if with_english:
        for ln in definition:
            body.append('<div class="eng">%s</div>' % escape(ln))
    ex = exchange_html(row[10], word)
    if ex:
        body.append(ex)
    meta = meta_html(row)
    if meta:
        body.append(meta)
    return '<d:entry id="e%d" d:title=%s>\n<d:index d:value=%s/>\n%s\n</d:entry>\n' % (
        lineno, quoteattr(word), quoteattr(word), '\n'.join(body))


def main():
    ap = argparse.ArgumentParser(description='ECDICT csv -> Apple DDK source xml')
    ap.add_argument('input', help='ecdict.csv / stardict.csv')
    ap.add_argument('-o', '--output', required=True, help='输出的 xml 路径')
    ap.add_argument('--tag', help='只保留含该考纲标签的词条，如 cet4')
    ap.add_argument('--limit', type=int, help='最多输出多少条（先做小样本用）')
    ap.add_argument('--no-english', action='store_true', help='不输出英文释义，只要中文')
    args = ap.parse_args()

    written = skipped = 0
    with open(args.input, encoding='utf-8', newline='') as fin, \
            open(args.output, 'w', encoding='utf-8') as fout:
        fout.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        fout.write('<d:dictionary xmlns="http://www.w3.org/1999/xhtml" '
                   'xmlns:d="http://www.apple.com/DTDs/DictionaryService-1.0.rng">\n')
        reader = csv.reader(fin)
        next(reader, None)
        for lineno, row in enumerate(reader, start=2):
            if len(row) < 11:
                row += [''] * (11 - len(row))
            if args.tag and args.tag not in unescape(row[7]).split():
                continue
            xml = entry_xml(row, lineno, not args.no_english)
            if xml is None:
                skipped += 1
                continue
            fout.write(xml)
            written += 1
            if args.limit and written >= args.limit:
                break
        fout.write('</d:dictionary>\n')
    print('写入 %d 条，跳过 %d 条 -> %s' % (written, skipped, args.output))


if __name__ == '__main__':
    main()