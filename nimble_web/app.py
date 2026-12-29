from flask import Flask,render_template,request,jsonify,send_file
from pathlib import Path
from io import BytesIO
from PIL import Image,ImageDraw,ImageFont
import json,zipfile
ROOT=Path(__file__).parent
app=Flask(__name__)
DATA=json.loads((ROOT/'data.json').read_text())
CANTRIPS=json.loads((ROOT/'spells.json').read_text())
SPREAD={'standard':[2,2,0,-1],'balanced':[2,1,1,0],'min-max':[3,1,-1,-1]}
BASE={'arcana':'int','examination':'int','finesse':'dex','influence':'wil','insight':'wil','lore':'int','might':'str','naturecraft':'wil','perception':'wil','stealth':'dex'}
SCHOOLS={'mage':['fire','ice','lightning'],'sheperd':['radiant','necrotic'],'stormshifter':['lightning','wind'],'songweaver':['wind']}
SIZE={'stoatling':'Small','orc':'Medium','goblin':'Small','gnome':'Small','changling':'Medium','human':'Medium','wyrdling':'Small','fiendkin':'Medium','dwarf':'Medium','beastfolk':'Medium','ratFolk':'Small','bunbun':'Small','halfling':'Small','elf':'Medium','planarbeing':'Medium','kobold':'Small','half-giant':'Large','crystalborn':'Medium','celestial':'Medium','dragonborn':'Medium'}

def character(p):
 race=p.get('race');role=p.get('class');bg=p.get('background');spread=p.get('spread')
 if race not in DATA['races'] or role not in DATA['classes'] or bg not in DATA['backgrounds'] or spread not in SPREAD:raise ValueError('Choose an ancestry, class, background and spread.')
 name=str(p.get('name','')).strip();nick=str(p.get('nickname','')).strip()
 if not name or len(name)>22 or len(nick)>22:raise ValueError('Name required, maximum 22 characters for each name.')
 try:stats={k:int(p['stats'][k]) for k in ['str','dex','int','wil']};pts={k:int(p.get('skills',{}).get(k,0)) for k in BASE}
 except (TypeError,ValueError,KeyError):raise ValueError('Invalid stat or skill value.')
 if sorted(stats.values())!=sorted(SPREAD[spread]):raise ValueError('Assign every stat value exactly once.')
 if sum(pts.values())!=4 or min(pts.values())<0:raise ValueError('Assign exactly four skill points.')
 skills={k:stats[v]+pts[k] for k,v in BASE.items()}
 hp=int(DATA['classes'][role]['starting hp']);speed=6;armor=stats['dex'];initiative=stats['dex'];wounds=6
 if race=='human':skills={k:v+1 for k,v in skills.items()};initiative+=1
 if race=='halfling':skills['stealth']+=1
 if race=='half-giant':skills['might']+=2
 if race=='turtlefolk':armor+=4;speed-=2
 if race=='dwarf':speed-=1;wounds+=1
 if race=='elf':speed+=1
 if race=='planarbeing':wounds-=2
 if race=='dragonborn':armor+=1
 if bg=='wild one':skills['naturecraft']+=1
 if bg=='fearless':initiative+=1;armor-=1
 if bg=='back out of retirement':wounds-=1
 if role=='zephyr':armor=stats['str']+stats['dex']
 die=int(DATA['classes'][role]['hit die'].split('d')[1]);count=1+(2 if race=='dwarf' else 0)+(1 if bg=='survivalist' else 0)
 if race=='oozeling':die={6:8,8:10,10:12,12:20,20:20}[die]
 schools=SCHOOLS.get(role,[]).copy()
 if role=='songweaver':
  extra=p.get('extra_school','fire')
  if extra not in CANTRIPS or extra=='wind':raise ValueError('Choose an additional school other than Wind.')
  schools.append(extra)
 all_spells=[{'school':school,**s} for school in schools for s in CANTRIPS[school]]
 selected=p.get('school_filters',schools)
 if not isinstance(selected,list) or any(k not in schools for k in selected):raise ValueError('Invalid spell-school filter.')
 spells=[spell for spell in all_spells if spell['school'] in selected]
 return dict(name=name,nickname=nick,race=race,role=role,background=bg,size=SIZE.get(race,p.get('size','Medium')),stats=stats,skills=skills,hp=hp,speed=speed,armor=armor,initiative=initiative,wounds=wounds,hit_dice=f'{count}d{die}',gear=DATA['classes'][role]['Gear'],class_ability=DATA['classes'][role]['lvl 1 ability'],race_ability=DATA['races'][race],background_ability=DATA['backgrounds'][bg],spells=spells,schools=schools,selected_schools=selected)

FONT=ROOT/'fonts'/'DejaVuSans.ttf'
def font(n):
 return ImageFont.truetype(str(FONT),n)
def lines(d,text,f,width):
 out=[]
 for para in str(text).split('\n'):
  row=''
  for word in para.split():
   test=(row+' '+word).strip()
   if row and d.textbbox((0,0),test,font=f)[2]>width:out.append(row);row=word
   else:row=test
  out.append(row)
 return out
def fit(d,text,box,maxsize=25,minsize=9,center=True,color="#392820"):
 x,y,w,h=box
 for n in range(maxsize,minsize-1,-1):
  f=font(n);ls=lines(d,text,f,w-8);lh=int(n*1.35)
  if len(ls)*lh<=h-4 and all(d.textbbox((0,0),line,font=f)[2]<w-7 for line in ls):break
 for i,line in enumerate(ls):
  if (i+1)*lh>h:break
  xx=x+(w-d.textbbox((0,0),line,font=f)[2])/2 if center else x+4
  d.text((xx,y+2+i*lh),line,font=f,fill=color)
def first(c):
 im=Image.open(ROOT/'static'/'nimblesheet.png').convert('RGB');d=ImageDraw.Draw(im)
 fields=[(c['name'],(29,120,325,40)),(c['nickname'],(375,120,217,40)),(c['race'],(614,120,215,40)),(c['role'],(30,191,217,40)),('1',(272,191,82,40)),(c['size'],(375,191,217,40)),(c['background'],(614,191,215,40))]
 fields += [(str(c['stats'][k]),(30,y,52,45)) for k,y in [('str',347),('dex',459),('int',570),('wil',680)]]
 fields += [(str(c[k]),(x,y,65,32)) for k,x,y in [('hp',121,324),('hp',207,324),('wounds',121,475),('wounds',207,475),('armor',164,548),('initiative',164,622),('speed',164,697)]]
 coords={'arcana':(324,347),'examination':(464,347),'finesse':(324,434),'influence':(464,434),'insight':(324,521),'lore':(464,521),'might':(324,608),'naturecraft':(464,608),'perception':(324,696),'stealth':(464,696)}
 fields += [(str(v),(coords[k][0],coords[k][1],67,34)) for k,v in c['skills'].items()]
 fields += [(c['hit_dice'],(682,804,50,24))]
 fields += [(item.strip(),(613,319+i*27,226,25)) for i,item in enumerate(c['gear'].split(',')[:15])]
 for text,box in fields:fit(d,text,box,20 if box[3]<30 else 26)
 return im

def blank(c,title,page):
 im=Image.new('RGB',(859,901),'#eee5e2');d=ImageDraw.Draw(im)
 d.rounded_rectangle((5,5,853,895),radius=9,outline='#a67b67',width=3)
 d.text((36,22),'NIMBLE',font=font(40),fill='#a67b67')
 d.text((36,77),title,font=font(23),fill='#493027')
 fit(d,f"{c['name']} | {c['role'].title()} | Page {page}",(440,32,372,42),19,center=False)
 d.line((25,113,831,113),fill='#a67b67',width=2)
 return im,d

def abilities(c):
 im,d=blank(c,'ABILITIES & FEATURES',2)
 y=132
 for title,text in [('CLASS ABILITIES',c['class_ability']),('ANCESTRY ABILITIES',c['race_ability']),('BACKGROUND ABILITIES',c['background_ability'])]:
  d.rounded_rectangle((20,y,838,y+40),radius=5,fill='#a67b67')
  d.text((34,y+8),title,font=font(19),fill='white')
  d.rounded_rectangle((20,y+44,838,y+223),radius=5,fill='#f8f0ea',outline='#a67b67',width=2)
  fit(d,text,(32,y+52,792,162),20,11,False)
  y+=244
 d.text((35,871),f"Cantrip schools: {', '.join(c['schools']) or 'None'}",font=font(14),fill='#493027')
 return im

def spell_pages(c):
    """Large-print spellbook: two spacious cards per page."""
    palette={'fire':('#9d4b3b','#f7e0d4'),'ice':('#477f9d','#e0edf1'),
             'lightning':('#80639e','#ebe2f3'),'necrotic':('#5e6573','#e5e4e9'),
             'radiant':('#b18b42','#f6edd7'),'wind':('#5d947d','#e0ede4')}
    out=[]
    for school in c['selected_schools']:
        spells=[s for s in c['spells'] if s['school']==school]
        for start in range(0,len(spells),2):
            im,d=blank(c,school.upper()+' | CANTRIP GRIMOIRE',3+len(out))
            dark,light=palette[school]
            d.text((38,126),f'{school.title()} School  |  {start//2+1} of {(len(spells)+1)//2}',font=font(20),fill='#6b5347')
            for i,spell in enumerate(spells[start:start+2]):
                y=173+i*350
                d.rounded_rectangle((23,y,836,y+330),radius=15,fill='#fffaf3',outline=dark,width=3)
                d.rounded_rectangle((32,y+10,827,y+75),radius=9,fill=dark)
                d.ellipse((47,y+29,73,y+55),outline='#fff2d8',width=3)
                fit(d,spell['name'],(90,y+17,716,53),maxsize=32,minsize=23,center=False,color='#fffaf3')
                d.text((42,y+91),'CANTRIP  |  '+school.upper(),font=font(20),fill=dark)
                d.rounded_rectangle((38,y+132,820,y+313),radius=8,fill=light)
                fit(d,spell['description'],(51,y+143,755,158),maxsize=25,minsize=17,center=False)
            out.append(im)
    return out

def pack(c):
 out=BytesIO()
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
  images=[first(c),abilities(c)]+spell_pages(c)
  for i,im in enumerate(images,1):
   buf=BytesIO();im.save(buf,'PNG');z.writestr(f'{i:02d}-'+('character' if i==1 else 'abilities' if i==2 else 'cantrips')+'.png',buf.getvalue())
 out.seek(0);return out
@app.get('/')
def home():return render_template('index.html',data=DATA)
@app.post('/api/character')
def api_character():
 try:return jsonify(character(request.get_json(silent=True) or {}))
 except ValueError as e:return jsonify(error=str(e)),400
@app.post('/api/download')
def download():
 try:c=character(request.get_json(silent=True) or {})
 except ValueError as e:return jsonify(error=str(e)),400
 return send_file(pack(c),mimetype='application/zip',as_attachment=True,download_name='nimble-character-sheets.zip')
if __name__=='__main__':app.run(debug=True)
