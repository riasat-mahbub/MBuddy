#!/usr/bin/env python3
"""Split phase0-report.html into anime-only and manga-only reports.

Strategy: Build the correct source cards for each medium by capturing and
replacing the exact grid HTML. Then patch everything else with replacements.
"""

import re, json

BASE = '/home/riasat/Projects/MBuddy/phase0-report.html'
OUT_ANIME = '/home/riasat/Projects/MBuddy/phase0-report-anime.html'
OUT_MANGA = '/home/riasat/Projects/MBuddy/phase0-report-manga.html'

# Map labels to their CSS colors
CARDS_COLORS = {
    'AniList': 'accent',
    'Jikan': 'warm',
    'MangaUpdates': 'success',
    'manami': 'danger',
    'Kitsu': 'accent',
    'MAL API v2': 'warm',
}

# ─── Read source cards from the base HTML ───
with open(BASE) as f:
    BASE_HTML = f.read()

def extract_card(html, h3_text):
    """Given a unique string inside a card's h3, return the whole card div."""
    idx = html.index(h3_text)
    start = html.rindex('<div class="card p-5">', 0, idx)
    depth = 0
    pos = start
    while pos < len(html):
        if html.startswith('<div', pos):
            depth += 1
        elif html.startswith('</div>', pos):
            depth -= 1
            if depth == 0:
                return start, pos + 6
        pos += 1
    raise ValueError(f'Could not find closing div for {h3_text}')

def replace_json_in_script(html, script_id, transformer):
    pattern = r'(<script id="' + re.escape(script_id) + r'" type="application/json">)(.*?)(</script>)'
    def replacer(m):
        return m.group(1) + json.dumps(transformer(json.loads(m.group(2)))) + m.group(3)
    return re.sub(pattern, replacer, html, count=1, flags=re.DOTALL)


def anime_mods(html):
    h = html

    # ─── Title & subtitle ───
    h = h.replace(
        'Phase 0 \u2014 Data Discovery Report',
        'Phase 0 \u2014 Anime Data Discovery Report'
    )
    h = h.replace(
        'MBuddy &middot; 10 seed entries &middot; 6 sources',
        'MBuddy &middot; 5 seed anime &middot; 6 sources (3 primary)'
    )

    # ─── Summary stat cards ───
    h = h.replace('5 anime + 5 manga (paired)', '5 anime entries')
    h = h.replace('120', '60')
    h = h.replace('20 entries \u00d7 6 sources', '10 entries \u00d7 6 sources')

    # ─── Source reliability table ───
    # Remove Manga column header
    h = h.replace(
        '<th class="pb-2 pr-4">Manga</th><th class="pb-2 pr-4">Anime</th>',
        '<th class="pb-2 pr-4">Anime</th>'
    )
    # Remove MU row (manga-only)
    h = h.replace(
        '<tr><td class="py-3 font-medium font-mono">MangaUpdates</td><td><span class="badge badge-green">Good</span></td><td><span class="badge badge-red">N/A</span></td><td class="font-mono text-sm">~15/min</td><td class="text-sm text-[var(--text-muted)]">Publishing metadata, demographics</td></tr>',
        ''
    )

    # ─── Source deep dive cards: build correct grid ───
    # Keep: AniList, Jikan, manami (1st), Kitsu, MAL API v2
    # Remove: MU, manami (2nd)
    anime_cards = ['AniList', 'Jikan', 'manami', 'Kitsu', 'MAL API v2']
    
    # Extract card positions
    card_positions = {}
    for label in anime_cards:
        if label == 'Jikan':
            h3 = '<h3 class="font-bold text-[var(--warm)]">Jikan (MAL) <span'
        elif label == 'Kitsu':
            h3 = '<h3 class="font-bold text-[var(--accent)]">Kitsu <span'
        elif label == 'MAL API v2':
            h3 = '<h3 class="font-bold text-[var(--warm)]">MAL API v2 <span'
        else:
            h3 = f'<h3 class="font-bold text-[var(--{CARDS_COLORS[label]})]">{label} <span'
        
        idx = h.index(h3)
        start = h.rindex('<div class="card p-5">', 0, idx)
        # Find matching </div>
        depth = 0
        pos = start
        while pos < len(h):
            if h.startswith('<div', pos):
                depth += 1
            elif h.startswith('</div>', pos):
                depth -= 1
                if depth == 0:
                    card_positions[label] = (start, pos + 6)
                    break
            pos += 1
    
    # Find grid boundaries
    grid_start = h.index('<div class="grid gap-6 md:grid-cols-2 mb-6">')
    gc = h.index('</div>', max(e for _, e in card_positions.values()))
    grid_end = gc + 6
    
    # Build the new grid content
    new_cards_html = ''.join(
        f'\n        {h[card_positions[label][0]:card_positions[label][1]]}\n'
        for label in anime_cards
    )
    new_grid = f'<div class="grid gap-6 md:grid-cols-2 mb-6">\n{new_cards_html}      </div>'
    
    old_grid = h[grid_start:grid_end]
    h = h.replace(old_grid, new_grid)

    # ─── Section 3.5: remove manga tab ───
    h = re.sub(
        r'<!-- MANGA TAB -->.*?<div x-show="tab===\'manga\'.*?</div>\s*\n\s*<!-- CASE STUDIES TAB -->',
        '<!-- CASE STUDIES TAB -->',
        h, count=1, flags=re.DOTALL
    )

    # ─── Update source descriptions ───
    h = h.replace(
        'Primary \u2014 richest metadata, no auth',
        'Primary source for anime metadata'
    )
    h = h.replace(
        'Cross-ref backbone via /mappings',
        'Cross-ref backbone \u2014 /mappings for ID resolution'
    )
    h = h.replace(
        'Official MAL \u2014 replaces Jikan for core',
        'Official MAL \u2014 scores, rank, stats, broadcasting'
    )
    h = h.replace(
        'Anime bonus only (streaming, trailer)',
        'Supplementary \u2014 trailer, streaming links, synonyms'
    )

    # ─── Radar chart legend: remove MU ───
    h = h.replace(
        '<div><span class="text-[var(--success)] font-bold">MangaUpdates</span><span class="text-[var(--text-muted)]"> \u2014 Publishing, classification (via categories), scoring (bayesian)</span></div>',
        ''
    )
    h = h.replace('\n        \n        ', '\n        ')

    # ─── Remove manga chart JS render calls (manga canvases don't exist) ───
    h = re.sub(
        r'\n            // Score spread charts[\s\S]*?chartOpts\(\'manga-score-chart\', scoreConfig\(.*?\)\);\n',
        '\n', h, count=1, flags=re.DOTALL
    )
    h = re.sub(
        r'\n            // Genre overlap charts[\s\S]*?chartOpts\(\'manga-genre-chart\', genreConfig\(.*?\)\);\n',
        '\n', h, count=1, flags=re.DOTALL
    )
    h = h.replace(
        "chartOpts('manga-agreement-chart', agreementConfig('Manga', this.agreementData.manga));\n",
        ''
    )

    # ─── Pipeline: remove MU step ───
    h = h.replace(
        '{o:3, src:\'MangaUpdates\', icon:\'\U0001f4d6\', why:\'Manga enrichment. ISBNs, publishers, author roles, Bayesian scores.\', dur:\'~14 days\', gain:\'Publishing data for 10k+ manga\'},\n            {o:4, src:\'Jikan\'',
        '{o:3, src:\'Jikan\''
    )

    # ─── ID corrections: filter to anime only ───
    old_ids_js = 'const data = [{"e":"Frieren anime","w":52991,"c":154587,"m":"MAL 52991 \u2192 AniList","n":"MAL ID \u2260 AniList ID"},{"e":"Solo Leveling manga","w":105231,"c":105398,"m":"Title search","n":"Na Honjaman Level Up"},{"e":"Attack on Titan manga","w":30090,"c":53390,"m":"MAL 23390 \u2192 AniList","n":""},{"e":"FMA manga","w":30001,"c":30025,"m":"MAL 25 \u2192 AniList","n":"30001 = Monster!"},{"e":"Berserk 2016 anime","w":101922,"c":21560,"m":"Title search","n":"101922 = Demon Slayer"},{"e":"Death Note manga","w":30004,"c":30021,"m":"MAL 21 \u2192 AniList","n":""},{"e":"Vinland Saga manga","w":85142,"c":30642,"m":"MAL 642 \u2192 AniList","n":""},{"e":"Made in Abyss manga","w":86284,"c":86551,"m":"Title search","n":""},{"e":"Monster manga","w":30001,"c":30001,"m":"Lucky coincidence","n":"Actually correct"}]'
    new_ids_js = 'const data = [{"e":"Frieren anime","w":52991,"c":154587,"m":"MAL 52991 \u2192 AniList","n":"MAL ID \u2260 AniList ID"},{"e":"Berserk 2016 anime","w":101922,"c":21560,"m":"Title search","n":"101922 = Demon Slayer"}]'
    h = h.replace(old_ids_js, new_ids_js)
    h = h.replace('9 Corrections', '2 Anime Corrections')
    h = h.replace('9/20 of our carefully chosen entries', '2/5 of our anime entries')

    # ─── Remove MU fuzzy matching table (manga-specific) ───
    h = re.sub(
        r'<div class="card p-6 mb-6">\s*<h3 class="font-semibold mb-4">MangaUpdates.*?</div>\s*</div>',
        '', h, count=1, flags=re.DOTALL
    )

    # ─── Recommendations: filter ───
    h = replace_json_in_script(h, 'recs-data', lambda data: {
        'items': [r for r in data['items']
                  if 'publishing' not in r['detail'].lower()
                  and 'manga' not in r['detail'].lower()
                  and 'MU' not in r['detail']]
    })

    # ─── Pipeline heading ───
    h = h.replace('Ingestion Pipeline Order', 'Anime Ingestion Pipeline Order')

    return h


def manga_mods(html):
    h = html

    # ─── Title & subtitle ───
    h = h.replace(
        'Phase 0 \u2014 Data Discovery Report',
        'Phase 0 \u2014 Manga &amp; Manhwa Data Discovery Report'
    )
    h = h.replace(
        'MBuddy &middot; 10 seed entries &middot; 6 sources',
        'MBuddy &middot; 5 seed manga &middot; 4 sources (3 primary)'
    )

    # ─── Summary stat cards ───
    h = h.replace('5 anime + 5 manga (paired)', '5 manga + manhwa entries')
    # Keep 120 (it's total raw files, still correct)
    # Don't change 20 entries × 6 sources (still correct)

    # ─── Source reliability table: remove anime column, remove Jikan + manami rows ───
    h = h.replace(
        '<th class="pb-2 pr-4">Manga</th><th class="pb-2 pr-4">Anime</th>',
        '<th class="pb-2 pr-4">Manga</th>'
    )
    h = h.replace(
        '<tr><td class="py-3 font-medium font-mono">Jikan</td><td><span class="badge badge-red">Broken</span></td><td><span class="badge badge-yellow">Partial</span></td><td class="font-mono text-sm">30/min</td><td class="text-sm text-[var(--text-muted)]">Anime bonus only (streaming, trailer)</td></tr>',
        ''
    )
    h = h.replace(
        '<tr><td class="py-3 font-medium font-mono">manami</td><td><span class="badge badge-red">N/A</span></td><td><span class="badge badge-green">Excellent</span></td><td class="font-mono text-sm">One-time</td><td class="text-sm text-[var(--text-muted)]">ID mapping backbone (41k entries)</td></tr>',
        ''
    )

    # ─── Source deep dive cards: build correct grid ───
    # Keep: AniList, MU, Kitsu, MAL API v2
    # Remove: Jikan, both manami cards
    manga_cards = ['AniList', 'MangaUpdates', 'Kitsu', 'MAL API v2']
    
    card_positions = {}
    for label in manga_cards:
        if label == 'Kitsu':
            h3 = '<h3 class="font-bold text-[var(--accent)]">Kitsu <span'
        elif label == 'MAL API v2':
            h3 = '<h3 class="font-bold text-[var(--warm)]">MAL API v2 <span'
        else:
            h3 = f'<h3 class="font-bold text-[var(--{CARDS_COLORS[label]})]">{label} <span'
        idx = h.index(h3)
        start = h.rindex('<div class="card p-5">', 0, idx)
        depth = 0
        pos = start
        while pos < len(h):
            if h.startswith('<div', pos):
                depth += 1
            elif h.startswith('</div>', pos):
                depth -= 1
                if depth == 0:
                    card_positions[label] = (start, pos + 6)
                    break
            pos += 1
    
    grid_start = h.index('<div class="grid gap-6 md:grid-cols-2 mb-6">')
    gc = h.index('</div>', max(e for _, e in card_positions.values()))
    grid_end = gc + 6
    
    new_cards_html = ''.join(
        f'\n        {h[card_positions[label][0]:card_positions[label][1]]}\n'
        for label in manga_cards
    )
    new_grid = f'<div class="grid gap-6 md:grid-cols-2 mb-6">\n{new_cards_html}      </div>'
    
    old_grid = h[grid_start:grid_end]
    h = h.replace(old_grid, new_grid)

    # ─── Update source descriptions for manga focus ───
    h = h.replace(
        'Primary \u2014 richest metadata, no auth',
        'Primary source for manga metadata'
    )
    h = h.replace(
        'Cross-ref backbone via /mappings',
        'Cross-ref backbone \u2014 /mappings + manga/manhwa subtype'
    )
    h = h.replace(
        'Official MAL \u2014 replaces Jikan for core',
        'Official MAL \u2014 scores, ranking, authors with Story/Art split'
    )

    # ─── Radar chart: remove Jikan + manami datasets + legends ───
    # Remove from datasets
    h = h.replace(
        ",\n                  {label:'Jikan', data:cats.map(c => c.jk/c.max*100), borderColor:'#fbbf24', backgroundColor:'rgba(251,191,36,.08)', pointBackgroundColor:'#fbbf24'}",
        ''
    )
    h = h.replace(
        ",\n                  {label:'manami', data:cats.map(c => c.ma/c.max*100), borderColor:'#f87171', backgroundColor:'rgba(248,113,113,.08)', pointBackgroundColor:'#f87171'}",
        ''
    )
    # Remove from legend
    h = h.replace(
        '<div><span class="text-[var(--warm)] font-bold">Jikan</span><span class="text-[var(--text-muted)]"> \u2014 Scoring, season/airing, media assets (trailer, streaming)</span></div>\n          ',
        ''
    )
    h = h.replace(
        '<div><span class="text-[var(--danger)] font-bold">manami</span><span class="text-[var(--text-muted)]"> \u2014 External IDs by far. Everything else is weak.</span></div>',
        ''
    )

    # ─── Remove anime + studio chart JS render calls (canvases don't exist) ───
    h = re.sub(
        r'\n            // Score spread charts[\s\S]*?chartOpts\(\'anime-score-chart\', scoreConfig\(.*?\)\);\n',
        '\n', h, count=1, flags=re.DOTALL
    )
    h = re.sub(
        r'\n            // Genre overlap charts[\s\S]*?chartOpts\(\'anime-genre-chart\', genreConfig\(.*?\)\);\n',
        '\n', h, count=1, flags=re.DOTALL
    )
    h = h.replace(
        "chartOpts('anime-agreement-chart', agreementConfig('Anime', this.agreementData.anime));\n",
        ''
    )
    # Remove studio chart JS block
    h = re.sub(
        r'\n            // Studio chart[\s\S]*?chartOpts\(\'studio-chart\',\s*\{[\s\S]*?\n            \}\);\n',
        '\n', h, count=1, flags=re.DOTALL
    )

    # ─── Section 3.5: remove anime tab, change default to manga ───
    h = re.sub(
        r'<!-- ANIME TAB -->.*?<div x-show="tab===\'anime\'.*?</div>\s*\n\s*<!-- MANGA TAB -->',
        '<!-- MANGA TAB -->',
        h, count=1, flags=re.DOTALL
    )
    h = h.replace(
        '<button @click="tab=\'anime\'" :class="tab===\'anime\' ? \'bg-[var(--accent)] text-[var(--bg)]\' : \'bg-[var(--bg-elevated)] text-[var(--text-muted)]\'" class="px-4 py-2 rounded-lg text-sm font-semibold transition-all">Anime Analysis</button>\n          ',
        ''
    )
    h = h.replace(
        '<div x-data="{tab: \'anime\'}">',
        '<div x-data="{tab: \'manga\'}">'
    )

    # ─── ID corrections: filter to manga only ───
    old_ids_js = 'const data = [{"e":"Frieren anime","w":52991,"c":154587,"m":"MAL 52991 \u2192 AniList","n":"MAL ID \u2260 AniList ID"},{"e":"Solo Leveling manga","w":105231,"c":105398,"m":"Title search","n":"Na Honjaman Level Up"},{"e":"Attack on Titan manga","w":30090,"c":53390,"m":"MAL 23390 \u2192 AniList","n":""},{"e":"FMA manga","w":30001,"c":30025,"m":"MAL 25 \u2192 AniList","n":"30001 = Monster!"},{"e":"Berserk 2016 anime","w":101922,"c":21560,"m":"Title search","n":"101922 = Demon Slayer"},{"e":"Death Note manga","w":30004,"c":30021,"m":"MAL 21 \u2192 AniList","n":""},{"e":"Vinland Saga manga","w":85142,"c":30642,"m":"MAL 642 \u2192 AniList","n":""},{"e":"Made in Abyss manga","w":86284,"c":86551,"m":"Title search","n":""},{"e":"Monster manga","w":30001,"c":30001,"m":"Lucky coincidence","n":"Actually correct"}]'
    new_ids_js = 'const data = [{"e":"Solo Leveling manga","w":105231,"c":105398,"m":"Title search","n":"Na Honjaman Level Up"},{"e":"Attack on Titan manga","w":30090,"c":53390,"m":"MAL 23390 \u2192 AniList","n":""},{"e":"FMA manga","w":30001,"c":30025,"m":"MAL 25 \u2192 AniList","n":"30001 = Monster!"},{"e":"Death Note manga","w":30004,"c":30021,"m":"MAL 21 \u2192 AniList","n":""},{"e":"Vinland Saga manga","w":85142,"c":30642,"m":"MAL 642 \u2192 AniList","n":""},{"e":"Made in Abyss manga","w":86284,"c":86551,"m":"Title search","n":""},{"e":"Monster manga","w":30001,"c":30001,"m":"Lucky coincidence","n":"Actually correct"}]'
    h = h.replace(old_ids_js, new_ids_js)
    h = h.replace('9 Corrections', '7 Manga Corrections (incl. 1 lucky hit)')
    h = h.replace('9/20 of our carefully chosen entries', '7/10 of our manga entries')

    h = h.replace(
        'The root cause is simple: many public datasets (and even some APIs) store "AniList ID" in a field that actually holds a MAL ID, assuming they\'re interchangeable.',
        'The root cause is simple: many public datasets (and even some APIs) store "AniList ID" in a field that actually holds a MAL ID, assuming they\'re interchangeable. For manga, the problem is compounded by manhwa/manhua entries that have no MAL equivalent \u2014 the Korean/Chinese communities use different platforms entirely.'
    )

    # ─── Pipeline: remove Jikan step ───
    # Remove from data array
    h = h.replace(
        ",\n            {o:4, src:'Jikan', icon:'\u2b50', why:'Anime bonus: rank, trailer, streaming. Skip manga (504s).', dur:'~5 days', gain:'Rank + media URLs for anime'}",
        ''
    )
    # Also remove trailing comma from removed items
    # The remaining is: {o:3, src:'MangaUpdates', ...}\n          ]
    # That's fine

    # ─── Recommendations: filter out anime-only ───
    h = replace_json_in_script(h, 'recs-data', lambda data: {
        'items': [r for r in data['items']
                  if 'anime' not in r['title'].lower()
                  and 'anime' not in r['detail'].lower()]
    })

    # ─── Pipeline heading ───
    h = h.replace('Ingestion Pipeline Order', 'Manga &amp; Manhwa Ingestion Pipeline Order')

    return h


# ─── Run ───
for mod_fn, out_path, label in [
    (anime_mods, OUT_ANIME, 'Anime'),
    (manga_mods, OUT_MANGA, 'Manga'),
]:
    print(f'Generating {label} report...')
    # Always start fresh from base
    with open(BASE) as f:
        result = mod_fn(f.read())
    with open(out_path, 'w') as f:
        f.write(result)
    print(f'  Written to {out_path} ({len(result.splitlines())} lines)')

print('Done.')
