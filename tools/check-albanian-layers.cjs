// Run against the static app. NODE_PATH may point to an existing Playwright install.
const assert = require('node:assert/strict');
const { launchBrowser } = require("./browser.cjs");
const base = process.env.ALBCIV_URL || 'http://127.0.0.1:8770/';

async function target(page, kind) {
  await page.evaluate(kind => {
    const app = window.__app, m = app.mapArt.model;
    let x, y;
    if (kind === 'resource') {
      const r = app.data.resources.items.find(r=>r.id==='osm-w337011902');
      x=app.w.grid.cx(r.cell); y=app.w.grid.cy(r.cell);
      app.setShowResources(true);
    } else if (kind === 'route') {
      const r=m.routes.find(t=>t.route.a==='durres_bari');
      x=r.pts[32]; y=r.pts[33];
    } else {
      const point=kind==='port' ? m.ports[0] : m.wonders.find(w=>w.data.id==='butrint');
      x=point.x; y=point.y;
    }
    app.flyTo(x,y,kind==='route' ? .5 : 2,150);
  },kind);
  await page.waitForFunction(()=>!window.__app.cam.moving);
  await page.waitForTimeout(180);
  return page.evaluate(kind=>{
    const app=window.__app, m=app.mapArt.model;
    let x,y;
    if (kind==='resource') {
      const r=app.data.resources.items.find(r=>r.id==='osm-w337011902');
      [x,y]=app.cam.toScreen(app.w.grid.cx(r.cell),app.w.grid.cy(r.cell));
    } else if(kind==='route') {
      const r=m.routes.find(t=>t.route.a==='durres_bari');
      [x,y]=app.cam.toScreen(r.pts[32],r.pts[33]);
    } else {
      const it=kind==='port' ? m.ports[0] : m.wonders.find(w=>w.data.id==='butrint');
      [x,y]=app.cam.toScreen(it.x,it.y);
    }
    // Some resources are drawn in hex corner slots. Find their visible button in a
    // one-tile neighbourhood, respecting city banners and every higher map layer.
    for(let d=0;d<85;d+=3) for(let angle=0;angle<360;angle+=15){
      const px=x+d*Math.cos(angle*Math.PI/180), py=y+d*Math.sin(angle*Math.PI/180);
      if (app.hitCity(px,py) || document.elementFromPoint(px,py)?.tagName!=='CANVAS') continue;
      const hit=app.hitLayer(px,py), resource=app.hitResource(px,py);
      if(kind==='resource' ? resource?.id==='osm-w337011902'&&!hit : hit?.item?.kind===kind) return {x:px,y:py};
    }
    throw Error('No visible '+kind+' at '+x+','+y+' (map radius '+app.cam.scale*app.w.grid.R+')');
  },kind);
}

async function verify(browser,width,height) {
  const mobile=width<600;
  const page=await browser.newPage({viewport:{width,height},hasTouch:mobile,isMobile:mobile});
  page.setDefaultTimeout(10000);
  const errors=[];
  page.on('pageerror',error=>errors.push(error.message));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  try {
    await page.goto(base);
    await page.waitForFunction(()=>window.__app?.mapArt?.model?.routes.length===82);
    await page.locator('#btn-maplayers').click();
    await page.locator('[data-toggle=trade]').click();
    await page.locator('#btn-maplayers').click();
    await page.waitForFunction(()=>new URLSearchParams(location.hash.slice(1)).get('layers')?.split(',').includes('trade'));
    const shared=page.url();
    await page.reload();
    await page.waitForFunction(()=>window.__app?.mapArt?.on.trade && window.__app.mapArt.model.routes.length===82);
    for (const kind of ['route','port','wonder','resource']) {
      if(kind==='port') {
        await page.locator('#btn-maplayers').click();
        await page.locator('[data-toggle=trade]').click();
        await page.locator('#btn-maplayers').click();
      }
      const pos=await target(page,kind);
      if(mobile) await page.touchscreen.tap(pos.x,pos.y);
      else await page.mouse.click(pos.x,pos.y);
      const panel=page.locator('#city-panel[data-kind=site]');
      await panel.waitFor();
      await page.waitForFunction(()=>new URLSearchParams(location.hash.slice(1)).has('site'));
      await page.reload();
      await panel.waitFor();
      const first=panel.locator('a[target=_blank]').first(), expected=await first.getAttribute('href');
      assert.ok(expected.startsWith('https://'));
      const publication=expected.split('#')[0];
      const outbound=page.context().waitForEvent('request',{
        predicate:r=>r.isNavigationRequest() && r.url().split('#')[0]===publication,
        timeout:15000,
      });
      const [request]=await Promise.all([outbound,first.click({noWaitAfter:true})]);
      console.log(width,kind,await panel.locator('h2').innerText(),'→',request.url());
      for (const other of page.context().pages()) if(other!==page) await other.close();
      await panel.locator('.cp-close').click();
    }
    await page.goto(base+'#advisor=commerce');
    await page.locator('.adv-bar[data-key="durres_bari:bari"]').click();
    await page.waitForSelector('.adv-body a[href="https://durresport.al/berths-terminals/"]');
    await page.waitForFunction(()=>!window.__app.cam.moving);
    assert.match(await page.locator('.adv-body').innerText(),/Freight volume for this pair is unknown/);
    await page.screenshot({path:'evidence/albania/commerce-'+width+'.png'});
    await page.locator('.adv-bar[data-key="durres_ancona:ancona"]').click();
    assert.match(await page.locator('.adv-body').innerText(),/second terminal lies beyond/);
    await page.locator('.adv-bar[data-key="osm-w256294603"]').click();
    await page.waitForFunction(()=>!window.__app.cam.moving);
    const roads = page.getByRole('table',{name:'Road corridors'});
    await roads.locator('.adv-tr[data-i="0"]').click();
    await page.waitForFunction(()=>window.__app.state.highlight?.cells.size>1 && !window.__app.cam.moving);
    await page.selectOption('#country','XK');
    await page.locator('.adv-bar[data-key="prishtina_station:peja_station"]').click();
    await page.waitForSelector('.adv-body a[href="https://www.trainkos.com/orari"]');
    assert.equal(await page.locator('.adv-bar[data-key="durres_bari:bari"]').count(),0);
    assert.match(await page.locator('.adv-body').innerText(),/Scheduled passenger train/);
    assert.ok(!(await page.locator('.adv-body').innerText()).includes('8.23M'));
    await page.waitForFunction(()=>!window.__app.cam.moving);
    await page.screenshot({path:'evidence/kosovo/commerce-'+width+'.png'});
    await page.locator('.adv-bar[data-key=PRN]').click();
    assert.match(await page.locator('.adv-body').innerText(),/4,600,484 passengers/);
    await page.locator('.adv-bar[data-key="tirana_east:prishtina_bus"]').click();
    assert.match(await page.locator('.adv-body').innerText(),/Cross-border passenger coach/);
    const returnLink=page.locator('.adv-body a[href="https://sap-rks.com/en/tickets/"]').first();
    await returnLink.waitFor();
    const measured = page.getByRole('list',{name:'Measured freight by airport pair'});
    assert.equal(await measured.getByRole('listitem').count(),3);
    await measured.locator('[data-key="BKPR:LTFJ"]').click();
    await page.locator('.adv-body').getByText('188.8 t of freight and mail in 2024, both directions combined.',{exact:false}).waitFor();
    assert.equal(await page.locator('.adv-body a', {hasText:'Filtered observations'}).count(),1);
    for (const [partner,total,outbound] of [['LTFJ','188.8 t','0 t'],['LTBU','61.4 t','Unknown']]) {
      await page.goto(base+'#site=route:BKPR:'+partner);
      await page.reload();
      const panel=page.locator('#city-panel[data-kind=site]');
      await panel.waitFor();
      assert.equal(await panel.locator('.stat-row').nth(0).locator('b').innerText(),total);
      assert.equal(await panel.locator('.stat-row').nth(2).locator('b').innerText(),outbound);
      assert.equal(await page.locator('#country').inputValue(),'XK');
      assert.match(await panel.getByRole('link',{name:'Filtered observations'}).getAttribute('href'),/avia_gor_tr/);
    }
    for (const [site,pattern] of [
      ['airport:PRN',/4,600,484/], ['wonder:gracanica',/724-004bis/],
      ['resource:osm-r16413656',/103.41 MW/], ['route:prishtina_station:peja_station',/Scheduled passenger train/],
    ]) {
      await page.goto(base+'#site='+site);
      await page.reload();
      const panel=page.locator('#city-panel[data-kind=site]');
      await panel.waitFor();
      assert.match(await panel.innerText(),pattern);
      assert.equal(await page.locator('#country').inputValue(),'XK');
      const link=panel.locator('a[target=_blank]').first(), publication=(await link.getAttribute('href')).split('#')[0];
      const request=page.context().waitForEvent('request',{predicate:r=>r.isNavigationRequest() && r.url().split('#')[0]===publication});
      await Promise.all([request,link.click({noWaitAfter:true})]);
      console.log(width,site,'→',publication);
      for(const other of page.context().pages()) if(other!==page) await other.close();
    }
    await page.goto(base+'#country=XK&advisor=energy');
    await page.reload();
    await page.locator('.adv-body').getByText('1,463.83 MW',{exact:true}).waitFor();
    assert.match(await page.locator('.adv-body').innerText(),/9 mapped plants with a rating/);
    assert.deepEqual(errors,[]);
    console.log(width,'restored layer flags',shared,'ranking and road corridor verified');
  } finally {
    await page.close();
  }
}

(async()=>{
  const browser=await launchBrowser();
  try {for(const [w,h] of [[1440,900],[390,844]]) await verify(browser,w,h);}
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
