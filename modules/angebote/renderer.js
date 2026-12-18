/* ══════════════════════════════════════════════
   MetzgerPost — Angebote Renderer
   Zeichnet eine Angebotsfolie (TV / Feed / Story) auf ein Canvas.
   Positionen kommen aus der Vorlage (vorlagen/<kunde>/<vorlage>.json),
   die Inhalte aus dem Angebot. Keine Abhängigkeiten.
══════════════════════════════════════════════ */
(function () {
  'use strict'

  const EINHEITEN = { kg: 'kg', '100g': '100 g', stueck: 'Stück' }
  const MONATE = ['Jan', 'Feb', 'März', 'Apr', 'Mai', 'Juni', 'Juli', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez']

  /* ── Formatierung ── */
  function formatPreis(wert) {
    if (wert === null || wert === undefined || wert === '') return ''
    const n = typeof wert === 'number' ? wert : parseFloat(String(wert).replace(',', '.'))
    if (!isFinite(n)) return ''
    return n.toFixed(2).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.')
  }

  function einheitText(einheit) {
    return '€ pro ' + (EINHEITEN[einheit] || 'kg')
  }

  // ISO-Datum (YYYY-MM-DD) als lokales Datum lesen, ohne Zeitzonen-Verschiebung
  function parseDatum(iso) {
    if (iso instanceof Date) return iso
    const [j, m, t] = String(iso).slice(0, 10).split('-').map(Number)
    return new Date(j, m - 1, t)
  }

  function formatZeitraum(von, bis) {
    if (!von || !bis) return ''
    const a = parseDatum(von), b = parseDatum(bis)
    const tag = d => String(d.getDate()).padStart(2, '0') + '. ' + MONATE[d.getMonth()]
    if (a.getFullYear() !== b.getFullYear()) {
      return 'vom ' + tag(a) + ' ' + a.getFullYear() + ' - ' + tag(b) + ' ' + b.getFullYear()
    }
    return 'vom ' + tag(a) + ' - ' + tag(b) + ' ' + b.getFullYear()
  }

  /* ── Bilder ── */
  const _cache = new Map()
  function ladeBild(src) {
    if (!src) return Promise.resolve(null)
    if (_cache.has(src)) return _cache.get(src)
    const p = new Promise(resolve => {
      const img = new Image()
      img.crossOrigin = 'anonymous'
      img.onload = () => resolve(img)
      img.onerror = () => { _cache.delete(src); resolve(null) }
      img.src = src
    })
    _cache.set(src, p)
    return p
  }

  /* ── Schriften ── */
  async function ladeSchriften(vorlage) {
    if (!document.fonts || !document.fonts.load) return
    const s = vorlage.schriften || {}
    try {
      await Promise.all([
        document.fonts.load('800 100px "' + (s.preis || 'Montserrat') + '"'),
        document.fonts.load('700 100px "' + (s.preis || 'Montserrat') + '"'),
        document.fonts.load('700 100px "' + (s.text || 'IBM Plex Serif') + '"')
      ])
    } catch (e) { /* Fallback-Schrift wird verwendet */ }
  }

  /* ── Zeichen-Helfer ── */
  function kreis(ctx, k, farbe, deckkraft) {
    ctx.save()
    if (deckkraft !== undefined) ctx.globalAlpha = deckkraft
    ctx.fillStyle = farbe
    ctx.beginPath()
    ctx.arc(k.x + k.d / 2, k.y + k.d / 2, k.d / 2, 0, Math.PI * 2)
    ctx.fill()
    ctx.restore()
  }

  function font(gewicht, groesse, familie) {
    return gewicht + ' ' + groesse + 'px "' + familie + '", sans-serif'
  }

  // Schriftgröße so weit verkleinern, bis der Text in maxW passt
  function passendeGroesse(ctx, text, gewicht, start, familie, maxW, minimum) {
    let g = start
    ctx.font = font(gewicht, g, familie)
    while (g > (minimum || 10) && ctx.measureText(text).width > maxW) {
      g -= 2
      ctx.font = font(gewicht, g, familie)
    }
    return g
  }

  function textZentriert(ctx, text, box, gewicht, groesse, familie, farbe, durchgestrichen) {
    ctx.save()
    ctx.font = font(gewicht, groesse, familie)
    ctx.fillStyle = farbe
    ctx.textBaseline = 'top'
    ctx.textAlign = 'center'
    const cx = box.x + box.w / 2
    ctx.fillText(text, cx, box.y)
    if (durchgestrichen) {
      const w = ctx.measureText(text).width
      const y = box.y + groesse * 0.52
      ctx.strokeStyle = farbe
      ctx.lineWidth = Math.max(2, groesse * 0.07)
      ctx.beginPath()
      ctx.moveTo(cx - w / 2, y)
      ctx.lineTo(cx + w / 2, y)
      ctx.stroke()
    }
    ctx.restore()
  }

  // Zeilenumbruch nach Wörtern; liefert Zeilen
  function umbrechen(ctx, text, maxW) {
    // eigener Zeilenumbruch (Enter) wird übernommen, danach automatisch nach Breite
    const zeilen = []
    for (const absatz of String(text).trim().split(/\n+/)) {
      let zeile = ''
      for (const w of absatz.trim().split(/\s+/)) {
        if (!w) continue
        const test = zeile ? zeile + ' ' + w : w
        if (ctx.measureText(test).width <= maxW || !zeile) zeile = test
        else { zeilen.push(zeile); zeile = w }
      }
      if (zeile) zeilen.push(zeile)
    }
    return zeilen
  }

  // Text mit max. Zeilen; verkleinert die Schrift, bis es passt.
  // reserve: Platz, der darunter noch frei bleiben muss (z. B. für den Zeitraum),
  // box.maxUnten: unterste erlaubte Kante des ganzen Blocks.
  function textBlock(ctx, text, box, familie, farbe, reserve) {
    let g = box.groesse
    const maxZ = box.maxZeilen || 2
    const zh = box.zeilenhoehe || 1.4
    let zeilen
    // Zuerst versuchen, den Text einzeilig zu halten (bis box.einzeiligMin), erst dann umbrechen
    if (box.einzeiligMin && !/\n/.test(String(text).trim())) {
      for (let e = box.groesse; e >= box.einzeiligMin; e -= 2) {
        ctx.font = font(700, e, familie)
        if (ctx.measureText(String(text).trim()).width <= box.w) { g = e; zeilen = [String(text).trim()]; break }
      }
    }
    if (!zeilen) for (;;) {
      ctx.font = font(700, g, familie)
      zeilen = umbrechen(ctx, text, box.w)
      const zuBreit = zeilen.some(z => ctx.measureText(z).width > box.w)
      const zuHoch = box.maxUnten !== undefined &&
        box.y + zeilen.length * g * zh + (reserve || 0) > box.maxUnten
      if ((zeilen.length <= maxZ && !zuBreit && !zuHoch) || g <= (box.minGroesse || 24)) break
      g -= 2
    }
    if (zeilen.length > maxZ) {
      zeilen = zeilen.slice(0, maxZ)
      let letzte = zeilen[maxZ - 1]
      while (letzte.length > 1 && ctx.measureText(letzte + '…').width > box.w) letzte = letzte.slice(0, -1)
      zeilen[maxZ - 1] = letzte.replace(/[\s,]+$/, '') + '…'
    }
    const lh = g * (box.zeilenhoehe || 1.4)
    ctx.save()
    ctx.fillStyle = farbe
    ctx.textBaseline = 'top'
    ctx.textAlign = 'left'
    // Canva setzt die erste Zeile mit halbem Zeilenabstand oben
    const oben = (lh - g) / 2
    if (!box.messen) zeilen.forEach((z, i) => ctx.fillText(z, box.x, box.y + oben + i * lh))
    ctx.restore()
    return box.y + zeilen.length * lh
  }

  function foto(ctx, img, f) {
    const cx = f.x + f.d / 2, cy = f.y + f.d / 2, r = f.d / 2
    ctx.save()
    ctx.beginPath()
    ctx.arc(cx, cy, r, 0, Math.PI * 2)
    ctx.closePath()
    ctx.clip()
    if (img) {
      // "cover": Bild füllt den Kreis, mittig zugeschnitten
      const s = Math.max(f.d / img.width, f.d / img.height)
      const w = img.width * s, h = img.height * s
      ctx.drawImage(img, cx - w / 2, cy - h / 2, w, h)
    } else {
      ctx.fillStyle = '#d9d4cc'
      ctx.fillRect(f.x, f.y, f.d, f.d)
      ctx.fillStyle = '#8a8070'
      ctx.font = font(700, Math.round(f.d / 14), 'IBM Plex Serif')
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillText('Kein Foto', cx, cy)
    }
    ctx.restore()
    if (f.rand) {
      ctx.save()
      ctx.strokeStyle = '#ffffff'
      ctx.lineWidth = f.rand
      ctx.beginPath()
      ctx.arc(cx, cy, r - f.rand / 2, 0, Math.PI * 2)
      ctx.stroke()
      ctx.restore()
    }
  }

  // Satz unter dem Produktnamen: „Pro kg gibt es 500 g Zaziki gratis dazu!“
  function zugabeSatz(angebot) {
    const z = angebot.zugabe && String(angebot.zugabe).trim()
    if (!z || formatPreis(angebot.streichpreis)) return ''
    // eigener Satz hat Vorrang (leer = kein Satz); ohne Angabe wird er vorgeschlagen
    if (angebot.zugabe_satz !== undefined && angebot.zugabe_satz !== null) return String(angebot.zugabe_satz).trim()
    return zugabeVorschlag(z, angebot.einheit)
  }
  function zugabeVorschlag(zugabe, einheit) {
    return 'Pro ' + (EINHEITEN[einheit] || 'kg') + ' gibt es ' + String(zugabe).trim() + ' gratis dazu!'
  }

  // Kleiner Kreis mit Zugabe: oben „gratis dazu“, darunter der Text (max. 3 Zeilen), als Block mittig im Kreis
  function zugabeKreis(ctx, L, F, S, text) {
    const k = L.kleinerKreis
    kreis(ctx, L.kleinerSchatten, F.schatten, L.kleinerSchatten.deckkraft)
    kreis(ctx, k, F.kreis)
    const label = 'gratis dazu'
    const gl = L.statt.groesse
    const maxW = k.d * 0.74
    let g = Math.round(L.alterPreis.groesse * 0.8), zeilen
    for (; g >= 16; g -= 2) {
      ctx.font = font(800, g, S.preis)
      zeilen = umbrechen(ctx, text, maxW)
      const breit = Math.max(...zeilen.map(z => ctx.measureText(z).width))
      // Zeilen müssen in den Kreis passen: weiter außen ist er schmaler
      const hoehe = gl * 1.25 + zeilen.length * g * 1.08
      if (zeilen.length <= 3 && breit <= maxW && hoehe <= k.d * 0.72) break
    }
    const zh = g * 1.08
    const hoehe = gl * 1.25 + zeilen.length * zh
    let y = k.y + k.d / 2 - hoehe / 2
    textZentriert(ctx, label, { x: k.x, y: y, w: k.d }, 700, gl, S.preis, F.weiss)
    y += gl * 1.25
    zeilen.forEach(z => { textZentriert(ctx, z, { x: k.x, y: y, w: k.d }, 800, g, S.preis, F.dunkelgruen); y += zh })
  }

  /* ── Hauptfunktion ──
     canvas:  HTMLCanvasElement
     vorlage: geparste preis-angebot.json
     format:  'tv' | 'feed' | 'story'
     angebot: { titel, preis, einheit, streichpreis, zugabe, zugabe_satz, gueltig_von, gueltig_bis, bild_url }
              (zugabe nur ohne Streichpreis: kleiner Kreis „gratis dazu“ + Satz unter dem Namen)
     basis:   URL-Ordner der Vorlage (für den Hintergrund), z. B. 'vorlagen/sorgundseitz/' */
  async function render(canvas, vorlage, format, angebot, basis) {
    const L = vorlage.formate[format]
    if (!L) throw new Error('Unbekanntes Format: ' + format)
    const F = vorlage.farben
    const S = vorlage.schriften
    canvas.width = L.breite
    canvas.height = L.hoehe
    const ctx = canvas.getContext('2d')

    const [bg, bild] = await Promise.all([
      ladeBild((basis || '') + L.hintergrund),
      ladeBild(angebot.bild_url),
      ladeSchriften(vorlage)
    ])

    // 1. Hintergrund
    if (bg) ctx.drawImage(bg, 0, 0, L.breite, L.hoehe)
    else { ctx.fillStyle = '#e8e6e1'; ctx.fillRect(0, 0, L.breite, L.hoehe) }

    // 2. Produktfoto
    foto(ctx, bild, L.foto)

    // 3. Großer Kreis mit Preis
    kreis(ctx, L.grosserKreis, F.kreis)
    const preisText = formatPreis(angebot.preis)
    if (preisText) {
      const g = passendeGroesse(ctx, preisText, L.preis.gewicht, L.preis.groesse, S.preis, L.preis.maxW, 40)
      // bei verkleinerter Schrift vertikal nachzentrieren
      const versatz = (L.preis.groesse - g) / 2
      textZentriert(ctx, preisText, { x: L.preis.x, y: L.preis.y + versatz, w: L.preis.w },
        L.preis.gewicht, g, S.preis, F.dunkelgruen)
    }
    textZentriert(ctx, einheitText(angebot.einheit), L.einheit, L.einheit.gewicht,
      passendeGroesse(ctx, einheitText(angebot.einheit), L.einheit.gewicht, L.einheit.groesse, S.preis, L.grosserKreis.d * 0.7, 20),
      S.preis, F.weiss)

    // 4. Kleiner Kreis mit Streichpreis – nur wenn vorhanden
    const alt = formatPreis(angebot.streichpreis)
    if (alt) {
      kreis(ctx, L.kleinerSchatten, F.schatten, L.kleinerSchatten.deckkraft)
      kreis(ctx, L.kleinerKreis, F.kreis)
      textZentriert(ctx, 'statt', L.statt, L.statt.gewicht, L.statt.groesse, S.preis, F.weiss)
      const altText = alt + ' €'
      const g = passendeGroesse(ctx, altText, L.alterPreis.gewicht, L.alterPreis.groesse, S.preis, L.alterPreis.maxW, 20)
      textZentriert(ctx, altText, { x: L.alterPreis.x, y: L.alterPreis.y + (L.alterPreis.groesse - g) / 2, w: L.alterPreis.w },
        L.alterPreis.gewicht, g, S.preis, F.dunkelgruen, true)
    } else if (angebot.zugabe && String(angebot.zugabe).trim()) {
      // 4b. Statt Streichpreis: Zugabe („gratis dazu“ + z. B. „500 g Zaziki“), im selben kleinen Kreis
      zugabeKreis(ctx, L, F, S, String(angebot.zugabe).trim())
    }

    // 5. Produktname + Zeitraum
    const zr = formatZeitraum(angebot.gueltig_von, angebot.gueltig_bis)
    const hw = zugabeSatz(angebot)
    const zeileZ = L.zeitraum.groesse * (L.zeitraum.zeilenhoehe || 1.4)
    if (!hw) {
      // ohne Zugabe: unverändert wie bisher
      const reserve = zr ? (L.zeitraum.abstand || 0) + zeileZ : 0
      const nameEnde = textBlock(ctx, angebot.titel || '', L.name, S.text, F.text, reserve)
      if (zr) zeitraumZeile(ctx, L, S, F, zr, nameEnde, 1, false)
      return canvas
    }
    // mit Zugabe: Name, Satz (1–2 Zeilen) und Zeitraum gemeinsam verkleinern, bis alles über maxUnten endet
    const maxUnten = L.name.maxUnten || L.hoehe
    const block = (k, messen) => {
      const ab = (L.zeitraum.abstand || 0) * k
      const zG = L.zeitraum.groesse * k
      ctx.font = font(700, Math.round(zG * 0.8), S.text)
      const hwZeilen = !/\n/.test(hw) && ctx.measureText(hw).width <= L.zeitraum.w ? 1 : 2
      const reserve = ab + hwZeilen * zG * (L.zeitraum.zeilenhoehe || 1.4) + (zr ? ab + zG * (L.zeitraum.zeilenhoehe || 1.4) : 0)
      let y = textBlock(ctx, angebot.titel || '', Object.assign({}, L.name, {
        groesse: L.name.groesse * k, einzeiligMin: L.name.einzeiligMin && L.name.einzeiligMin * k,
        minGroesse: (L.name.minGroesse || 24) * k, messen }), S.text, F.text, reserve)
      // Satz, z. B. „Pro kg gibt es 500 g Zaziki gratis dazu! Nur solange der Vorrat reicht.“
      y = textBlock(ctx, hw, {
        x: L.zeitraum.x, y: y + ab, w: L.zeitraum.w, groesse: zG, zeilenhoehe: L.zeitraum.zeilenhoehe,
        einzeiligMin: Math.round(zG * 0.8), maxZeilen: 2, minGroesse: Math.round(zG * 0.7), messen
      }, S.text, F.weiss)
      if (zr) y = zeitraumZeile(ctx, L, S, F, zr, y, k, messen)
      return y
    }
    let k = 1
    while (k > 0.6 && block(k, true) > maxUnten) k -= 0.05
    block(k, false)
    return canvas
  }

  function zeitraumZeile(ctx, L, S, F, zr, nachY, k, messen) {
    return textBlock(ctx, zr, {
      x: L.zeitraum.x, y: nachY + (L.zeitraum.abstand || 0) * k, w: L.zeitraum.w,
      groesse: L.zeitraum.groesse * k, zeilenhoehe: L.zeitraum.zeilenhoehe,
      maxZeilen: L.zeitraum.maxZeilen || 1, minGroesse: Math.round(L.zeitraum.groesse * 0.75 * k), messen
    }, S.text, F.text)
  }

  function alsBlob(canvas, typ, qualitaet) {
    return new Promise(resolve => canvas.toBlob(resolve, typ || 'image/jpeg', qualitaet || 0.95))
  }

  window.MPAngebotRenderer = { render, zugabeVorschlag, alsBlob, formatPreis, formatZeitraum, einheitText, parseDatum, ladeBild }
})()
