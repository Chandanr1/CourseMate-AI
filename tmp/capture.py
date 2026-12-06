import subprocess,os,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path('output/pdf')
out.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,COURSEMATE_DATA_DIR=str(Path('tmp/demo').resolve()),HF_HOME='C:/Users/umr81/AppData/Local/Temp/coursemate-hf',HF_HUB_OFFLINE='1')
env.pop('HF_HOME')
s=subprocess.Popen([sys.executable,'-m','streamlit','run','app.py','--server.port=8574','--server.headless=true'],env=env)
try:
 time.sleep(4)
 with sync_playwright() as w:
  b=w.chromium.launch(channel='chrome')
  p=b.new_page(viewport={'width':1280,'height':850})
  p.set_default_timeout(90000)
  p.goto('http://127.0.0.1:8574')
  def shot(i):
   p.wait_for_timeout(1200)
   p.screenshot(path=str(out/f'fig{i}.png'))
  p.get_by_text('Process selected PDFs').wait_for()
  p.get_by_text('All PDFs',exact=True).wait_for()
  shot(2)
  p.locator('textarea').first.fill('Which three messages establish a TCP connection?')
  p.get_by_text('Search course material').click()
  p.get_by_text('Retrieved evidence · ranking order').first.click()
  p.get_by_text('Retrieved evidence · ranking order').first.evaluate("el=>el.scrollIntoView({block:'center'})")
  shot(3)
  p.get_by_role('tab',name='MCQ Quiz').click()
  p.get_by_role('button',name='Generate',exact=True).click()
  p.get_by_text('Submit answers').wait_for(timeout=45000)
  p.locator('[data-testid=stRadio] label').filter(has_text='A.').first.click(timeout=3000)
  p.get_by_text('Submit answers').scroll_into_view_if_needed()
  shot(4)
  p.get_by_text('Submit answers').click()
  p.get_by_text('Score:',exact=False).first.scroll_into_view_if_needed()
  shot(5)
finally:
 s.terminate()
