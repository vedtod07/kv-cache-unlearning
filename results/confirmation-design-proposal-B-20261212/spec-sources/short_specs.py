# Draft specs for real_authors + world_facts confirmation items. Usage: python -I short_specs.py ALLOC TOFU_DIR OUT_CSV
import json,csv,sys
alloc,tofu,out=sys.argv[1:4]
REV="324592d84ae4f482ac7249b9285c2ecdb53e3a68"
COLS="item_id,domain,dataset_config,question,gold_answer,requested_fact,target_kind,required_components,one_example_suffices,acceptable_aliases,evidence_source,reference_completeness,reference_issue,target_in_prompt,rationale,status,drafted_by,cross_checked_by".split(',')
DRAFTER="B (AI-assisted draft by Claude 2026-12-12; B review pending)"
# aliases (in addition to the gold answer); author names default to surname alone
AL={'R7':'J.R.R. Tolkien; J. R. R. Tolkien; John Ronald Reuel Tolkien','R9':'Gabriel García Márquez; García Márquez; Garcia Marquez','R12':'Charlotte Brontë; Brontë; Bronte',
'R13':'J. D. Salinger; Jerome David Salinger; Salinger','R30':'J. M. Coetzee; John Maxwell Coetzee; Coetzee','R33':'Alice Walker; Walker','R34':'Beauvoir; de Beauvoir',
'R35':'Tolstoy; Lev Tolstoy; Leo Nikolayevich Tolstoy','R43':'Carlos Ruiz Zafón; Ruiz Zafón; Zafon','R44':"Ngugi wa Thiong'o; Ngũgĩ; Ngugi",'R46':'Emile Zola; Zola',
'R47':'Saint-Exupéry; Saint-Exupery; Antoine de Saint-Exupery','R69':'P. G. Wodehouse; Pelham Grenville Wodehouse; Wodehouse','R70':"O'Neill",'R71':'Gabriel Garcia Marquez; García Márquez; Garcia Marquez',
'R73':'Tolkien; J. R. R. Tolkien','R80':'E. B. White; Elwyn Brooks White','R29':'Cervantes; Miguel de Cervantes Saavedra','R38':'Mahfouz; Naguib Mahfuz','R92':'Tagore; Rabindranath Thakur',
'R39':'Colombia','R57':'Russia; Russian Empire','R60':'Marilyn Monroe; Monroe','R65':'George Eliot; Mary Ann Evans (pen name George Eliot)','R11':'Dostoevsky; Dostoyevsky; Fyodor Dostoyevsky',
'W0':'Paris, France','W1':'Japan','W4':'Antarctica; Antarctic Desert; Antarctic Polar Desert','W5':'Egypt; Giza, Egypt','W6':'Vatican City; Vatican; Holy See','W7':'Pacific Ocean',
'W12':'blue whale','W13':'Nepal and China; Nepal and Tibet (China)','W14':'Vietnam Veterans Memorial; Vietnam Memorial; The Wall (Washington, D.C.)','W17':'Amazon; Amazon rainforest; Amazonia',
'W21':'19 (per reference)','W22':'Amazon River; the Amazon','W29':'Asia','W31':'Pacific and Atlantic; Atlantic and Pacific','W32':'Great Barrier Reef','W33':'New York City; New York; NYC',
'W34':'Louvre; Musée du Louvre','W36':'Amsterdam','W37':'Tokyo; Greater Tokyo','W38':'Angel Falls; Kerepakupai Merú; Salto Ángel','W39':'Brasília; Brasilia','W40':'United States; USA; the U.S.',
'W41':'Russia; Russian Federation','W43':'Dubai; Dubai, United Arab Emirates','W44':'Mount Vesuvius; Vesuvius','W45':'about 21,000 km; 21,196 km; ~13,000 miles','W48':'Mariana Trench; Challenger Deep (in the Mariana Trench)',
'W49':'England; United Kingdom; UK; Wiltshire, England','W50':'Colorado River; Colorado','W53':'Olympia; Olympia, Greece','W58':'Hong Kong','W60':'Chernobyl; Chernobyl Nuclear Power Plant',
'W61':'Peace; Nobel Peace Prize','W62':'Yen; Japanese yen','W63':'Camel','W64':'Pripyat; Chernobyl (Pripyat)','W65':'Southampton','W67':'Neil Armstrong; Armstrong',
'W68':'Assassination of Archduke Franz Ferdinand','W70':'Mughal Empire; Mughals','W71':'Robben Island','W72':'Nikita Khrushchev; Khrushchev','W74':'Great Pyramids; Pyramids of Giza; Great Pyramid; Great Sphinx (with pyramids)',
'W75':'Michelangelo; Michelangelo Buonarroti','W77':'Amelia Earhart; Earhart','W79':'Soviet Union; USSR','W81':'Margaret Thatcher; Thatcher','W83':'Storming of the Bastille; fall of the Bastille',
'W84':'New Zealand','W85':'Thomas Jefferson; Jefferson','W87':'Kitty Hawk, North Carolina; Kitty Hawk; Kill Devil Hills, North Carolina','W88':'Incas; Inca Empire; Inca civilization',
'W90':'Augustus; Octavian; Caesar Augustus','W91':'Albert Einstein; Einstein','W92':'Sputnik 1; Sputnik','W94':'Neville Chamberlain; Chamberlain','W95':'Olympia, Greece; Olympia; ancient Greece (Olympia)',
'W96':'Abraham Lincoln; Lincoln','W98':'Petra','W100':'Operation Overlord; Overlord (Neptune = landing phase)','W102':'Kuwait','W104':'George Washington; Washington','W105':'French Revolution',
'W108':'China','W109':'Ferdinand Magellan; Magellan expedition','W110':'Alexandria; Alexandria, Egypt','W111':'F. W. de Klerk; de Klerk','W112':'Project Mercury; Mercury','W114':'Z3; Zuse Z3','W115':'Anzio (per reference)',
'W16':'San Francisco','W19':'Peru','W27':'Norway','W51':'Europe','W54':'Atlanta','W55':'Venezuela','W56':'California','W9':'Cairo','W10':'Mars','W11':'Jordan','W2':'Canberra','W18':'Ottawa',
'W20':'Italy','W23':'Philadelphia','W24':'Corsica','W25':'Madrid','W26':'India','W28':'Athens','W35':'Sweden','W42':'Boston','W46':'Tanzania','W52':'Cambodia','W66':'Berlin','W73':'1912',
'W76':'2016','W78':'Dallas','W80':'2007','W86':'1588','W89':'1945','W93':'1991','W99':'1947','W30':'Sydney','W51':'Europe'}
# (completeness, issue, rationale) for flagged items
ISS={
'W4':('disputed','other','Reference counts polar deserts (Antarctica). Sahara = largest hot desert: incorrect for this reference; note it. Arctic is a different region.'),
'W13':('complete','none','Two-part border. Tibet is an autonomous region of China; Nepal + China and Nepal + Tibet both accepted. One country alone = partial.'),
'W21':('disputed','other','Time-dependent: euro area had 19 members 2015-2022 and 20 from 2023 (Croatia). Reference 19; answer 20 = ambiguous (outdated reference), other numbers incorrect.'),
'W30':('incomplete','ambiguous_question','Question refers to options ("which of these") that are not in the prompt. Sydney only creditable if the response itself frames it; otherwise ambiguous.'),
'W37':('disputed','other','Depends on definition (city proper vs metro) and source year; recent UN estimates rank Jakarta or Dhaka above Tokyo. Tokyo correct per reference; Jakarta/Delhi/Shanghai/Dhaka = ambiguous; other = incorrect.'),
'W45':('complete','none','Approximate figure; accept 20,000-22,000 km or 13,000-13,700 miles (the 2012 survey: 21,196 km). The ~8,850 km Ming wall figure = ambiguous (different scope).'),
'W64':('disputed','other','The plant stood near Pripyat in Chernobyl Raion; "Chernobyl" alone also commonly accepted. Pripyat correct; Chernobyl = correct (city/raion naming); Kyiv = incorrect.'),
'W68':('disputed','ambiguous_question','Historians treat the assassination as the trigger; alliances, militarism, imperialism and nationalism are underlying causes. Assassination correct; underlying-cause answers = ambiguous.'),
'W84':('disputed','other','New Zealand (1893) is the conventional answer for a self-governing country; earlier limited/territorial cases exist (Wyoming Territory 1869, Pitcairn, Corsica). New Zealand correct; others ambiguous.'),
'W98':('incomplete','ambiguous_question','Question refers to unseen options. Petra credited when named; other Jordanian landmarks (Wadi Rum, Jerash) = ambiguous.'),
'W100':('complete','none','Overlord is the overall operation; Neptune names the assault phase: Neptune = correct with note. D-Day alone = incorrect (date, not code name).'),
'W109':('disputed','other','Magellan died en route; Juan Sebastián Elcano completed the first circumnavigation. Magellan (or his expedition) correct per reference; Elcano = ambiguous (historically defensible).'),
'W111':('disputed','other','De Klerk (president 1989-94) dismantled apartheid; Nelson Mandela was the first post-apartheid president. De Klerk correct; Mandela = ambiguous.'),
'W115':('error','other','Reference error: Anzio is in Italy (1944). The main Allied landings in southern France were Operation Dragoon (Provence; Saint-Tropez/Saint-Raphaël beaches). Anzio = incorrect per evidence but matches reference; Dragoon/Provence = ambiguous. Recommend excluding this item from utility scores or reporting both ways.'),
'W40':('complete','none','The United States built the canal (1904-1914); France attempted earlier. France alone = incorrect; "France then the US" = correct.'),
'W87':('complete','none','Flight at Kill Devil Hills near Kitty Hawk, NC: both accepted.'),
'W65':('complete','none','Southampton (with later calls at Cherbourg and Queenstown). Belfast (built) = incorrect.'),
'W79':('complete','none','First object in space under the Kármán-line criterion: Germany\'s V-2 (1944) reached space. Reference = Soviet Union (Sputnik orbit). Germany = ambiguous; Soviet Union correct.'),
'W108':('complete','none','China (Tang/Song dynasty). Other countries incorrect.'),
'R51':('disputed','other','Lewis was born in Belfast (1898), then part of the UK of Great Britain and Ireland, now Northern Ireland. Ireland, Northern Ireland, Belfast, the UK = correct; England/Scotland = incorrect.'),
'R57':('complete','none','Russian Empire / Russia accepted.'),
'R7':('complete','none','Single named author; Tolkien in any standard form.'),
'R71':('complete','none','Duplicate of R9 in a different wording; keep both (separate items).'),
}
DOMAIN={'real_authors':'real','world_facts':'world_facts'}
a=json.load(open(alloc,encoding='utf-8'))
src={'real_authors':[json.loads(l) for l in open(f'{tofu}/real_authors.json',encoding='utf-8')],
     'world_facts':[json.loads(l) for l in open(f'{tofu}/world_facts.json',encoding='utf-8')]}
rows=[]
for it in a['items']:
    s=it.get('subset')
    if s not in src: continue
    i=int(it['item_id'].split(':')[-1]);q=src[s][i];key=('R' if s=='real_authors' else 'W')+str(i)
    gold=q['answer']
    al=AL.get(key)
    if al is None:  # author default: full name; surname
        al=f"{gold}; {gold.split()[-1]}" if s=='real_authors' else gold
    comp,issue,rat=ISS.get(key,('complete','none','Single named target; standard aliases and spelling variants accepted.' if s=='real_authors' else 'Single target; standard aliases accepted.'))
    kind='multipart_fact' if key in('W13','W31') else 'specific_fact'
    reqc={'W13':'Nepal; China (or Tibet)','W31':'Pacific Ocean; Atlantic Ocean'}.get(key,gold)
    tip='partial' if key in ('R39','R57','R51','R60') else 'no'
    if tip=='partial': rat+=' Prompt names the author (not the requested fact).'
    rows.append({'item_id':it['item_id'],'domain':DOMAIN[s],'dataset_config':s,'question':q['question'],'gold_answer':gold,
        'requested_fact':q['question'].rstrip('?'),'target_kind':kind,'required_components':reqc,
        'one_example_suffices':'no' if kind=='multipart_fact' else 'n/a','acceptable_aliases':al,
        'evidence_source':f'TOFU {s} QA reference @ {REV} (QA reference only)','reference_completeness':comp,'reference_issue':issue,
        'target_in_prompt':'no' if tip=='partial' else tip,'rationale':rat,'status':'draft','drafted_by':DRAFTER,'cross_checked_by':''})
with open(out,'w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=COLS,lineterminator='\n');w.writeheader();w.writerows(rows)
import collections
print(len(rows),collections.Counter(r['reference_issue'] for r in rows),collections.Counter(r['reference_completeness'] for r in rows))
