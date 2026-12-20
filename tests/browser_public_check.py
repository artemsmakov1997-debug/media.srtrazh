"""Retained public-page regressions independent of the removed product."""
def public_ui(browser, base, site):
    context = browser.new_context(viewport={"width":1280,"height":900})
    try:
        page=context.new_page()
        # About: the Russia map runs in an isolated HTML iframe.
        page.goto(base + "/about.html")
        screen = page.locator("#aboutMonitorScreen")
        intro = page.locator("#aboutStageIntro")
        film = page.locator("#aboutFilm")
        movie = page.frame_locator("#aboutFilmFrame")
        assert intro.is_visible()
        assert film.get_attribute("data-film-status") in ("playing", "complete")
        assert movie.locator("#stage .map svg").count() == 1
        assert movie.locator("#dots").count() == 1
        # No 16:9 black side bars: stage must fill the iframe's viewport.
        assert movie.locator("#stage").evaluate(
            "el => Math.abs(el.getBoundingClientRect().width - innerWidth) <= 2")
        assert movie.locator("#stage").evaluate(
            "el => Math.abs(el.getBoundingClientRect().height - innerHeight) <= 2")
        assert movie.locator(".end .logo").inner_text() == "МЕДИА.СТРАЖ"
        assert movie.locator(".ring").count() >= 10
        assert page.locator(".about-stage").count() == 4
        assert page.locator('[data-about-channel]').count() == 3
        assert page.locator(".about-monitor-choices .about-choose").all_inner_texts() == [
            "Принципы", "Возможности", "Создатель"]
        assert page.locator(".about-channel-nav,.about-stage-heading,.about-side").count() == 0
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
        speed = page.locator("#aboutFilmSpeed")
        replay = page.locator("#aboutFilmReplay")
        assert speed.inner_text() == "Скорость ×1"
        speed.click()
        assert speed.inner_text() == "Скорость ×2"
        speed.click()
        assert speed.inner_text() == "Скорость ×3"
        replay.click()
        assert film.get_attribute("data-film-status") == "playing"
        page.wait_for_function(
            'document.querySelector("#aboutFilm").dataset.filmStatus === "complete"', timeout=11000)
        # Replaying resets all CSS animations, rather than only the label.
        replay.click()
        assert film.get_attribute("data-film-status") == "playing"
        # Restart is deferred over frames, avoiding a synchronous layout flush.
        movie.locator("#stage.go").wait_for()
        assert "void st.offsetWidth" not in (site / "about-map-film.html").read_text(encoding="utf-8")
        assert movie.locator(".ring").count() >= 10
        principles = page.locator('[data-about-channel="principles"]')
        principles.click()
        assert page.locator("#aboutStagePrinciples").is_visible()
        assert principles.inner_text() == "Назад"
        principles_movie = page.frame_locator("#aboutPrinciplesFilmFrame")
        assert principles_movie.locator("#stage").is_visible()
        assert principles_movie.locator(".sc").count() == 5
        assert page.locator("#aboutPrinciplesReplay").is_visible()
        page.wait_for_timeout(550)
        assert page.locator(".about-stage:visible").count() == 1
        opportunities = page.locator('[data-about-channel="opportunities"]')
        opportunities.click()
        assert opportunities.inner_text() == "Назад"
        assert page.locator("#aboutStageOpportunities").is_visible()
        assert page.locator("#aboutStageOpportunities .about-audience, #aboutStageOpportunities .about-stage-shell").count() == 0
        assert page.frame_locator("#aboutFeaturesFilmFrame").locator("#stage").is_visible()
        assert page.locator("#aboutFeaturesReplay").is_visible()
        creator = page.locator('[data-about-channel="creator"]')
        creator.click()
        assert page.locator("#aboutStageCreator").is_visible()
        assert creator.inner_text() == "Назад"
        creator_movie = page.frame_locator("#aboutCreatorFilmFrame")
        assert creator_movie.locator("#authorMeshCanvas").count() == 1
        assert creator_movie.locator("#authorMeshCanvas").get_attribute("data-model-kind") == "3d-mesh"
        assert creator_movie.locator(".ch a").evaluate_all(
            'links => links.map(a => a.getAttribute("href"))') == [
                "https://t.me/iznankamedia", "mailto:artem_shmakow@vk.com"]
        assert page.locator("#aboutCreatorReplay").is_visible()
        creator.click()
        assert intro.is_visible()
        page.wait_for_timeout(550)
        assert page.locator(".about-stage:visible").count() == 1
        assert creator.inner_text() == "Создатель"
        assert screen.evaluate('el => el.clientWidth > 0')
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
        # Desktop rating CTA now visibly glows only on hover.
        page.goto(base + "/index.html")
        full_list = page.locator(".show-full-list-trigger.full-list-button-desktop")
        normal_style = full_list.evaluate(
            'el => ({background:getComputedStyle(el).backgroundImage, shadow:getComputedStyle(el).boxShadow})')
        full_list.hover()
        page.wait_for_timeout(260)
        hovered_style = full_list.evaluate(
            'el => ({background:getComputedStyle(el).backgroundImage, shadow:getComputedStyle(el).boxShadow})')
        assert normal_style != hovered_style
        # Archive starts directly with search/filter controls on desktop.
        page.goto(base + "/archive.html")
        page.wait_for_selector('#archiveList .archive-item')
        assert page.locator(".archive-top-row, .section-subtitle, #manipCounter").count() == 0
        assert page.locator("#archiveList .archive-item").count() > 0
        page.goto(base + "/about.html")
        assert page.frame_locator("#aboutFilmFrame").locator(".logo").count() == 1
        # The iframe and controls stay within the TV monitor.
        page.goto(base + "/about.html")
        page.frame_locator("#aboutFilmFrame").locator("#stage").wait_for()
        geometry = page.evaluate("""() => {
            const monitor = document.querySelector('#aboutMonitorScreen').getBoundingClientRect();
            const film = document.querySelector('#aboutFilm').getBoundingClientRect();
            const iframe = document.querySelector('#aboutFilmFrame').getBoundingClientRect();
            const controls = document.querySelector('.about-film-controls').getBoundingClientRect();
            return {monitor,film,iframe,controls};
        }""")
        assert abs(geometry["monitor"]["width"] - geometry["film"]["width"]) <= 2, geometry
        assert abs(geometry["iframe"]["width"] - geometry["film"]["width"]) <= 2, geometry
        assert geometry["controls"]["bottom"] <= geometry["film"]["bottom"] + 2, geometry
        # Desktop methodology: each header owns its details button.
        page.goto(base + "/method.html")
        assert page.locator("#pipelineGrid .pipe-num").count() == 0

        # A highlighted step owns the only running scene. On phones the same
        # illustration belongs to the selected details dialog.
        cards = page.locator("#pipelineGrid .pipeline-card")
        scenes = cards.locator('.pipe-film > svg[role="img"]')
        assert cards.locator(".pipe-film:visible").count() == 3
        # Keep the original three in-card viewports, including their aspect ratio.
        frames = scenes.evaluate_all("els => els.map(el => el.getBoundingClientRect())")
        assert len(frames) == 3 and all(
            abs(frame["y"] - frames[0]["y"]) < 2 and
            abs(frame["height"] - frame["width"] * 180 / 312) < 1
            for frame in frames), frames
        assert (site / "method-globe.svg").is_file()
        assert scenes.nth(1).locator(".pipe-selection text").text_content() == "неизбежный крах"
        for i in range(3):
            cards.nth(i).locator(".pipe-film.playing").wait_for(timeout=6000)
            assert page.locator(".pipe-film.playing").count() == 1
            assert cards.nth(i).evaluate("""card => card.classList.contains('is-active')
                && card.querySelector('.pipe-film').getAnimations({subtree:true}).length > 0""")
            if i < 2:
                assert cards.last.locator(".pipe-value").evaluate(
                    "el => Math.round(parseFloat(getComputedStyle(el).getPropertyValue('--pipe-percent')))") == 22
                # The headline must pass through the gutter, above both card borders.
                page.wait_for_function("""i => {
                    const cards = document.querySelectorAll('#pipelineGrid .pipeline-card');
                    const headline = cards[i].querySelector('.pipe-glass');
                    const gap = (cards[i].getBoundingClientRect().right +
                                 cards[i+1].getBoundingClientRect().left) / 2;
                    const box = headline.getBoundingClientRect();
                    if (!(box.left < gap && box.right > gap)) return false;
                    // The duplicate used for the flight normally ignores pointer input.
                    headline.style.pointerEvents = 'auto';
                    const visible = document.elementsFromPoint(gap, box.y + box.height/2).includes(headline);
                    headline.style.removeProperty('pointer-events');
                    return visible;
                }""", arg=i, timeout=6000)
        # The completed rating stays readable, then a new cycle starts at the source.
        page.wait_for_function("""() => getComputedStyle(document.querySelector(
            '#pipelineGrid .pipe-rating.playing .pipe-value')).getPropertyValue('--pipe-percent').trim() === '30'
        """, timeout=5000)
        cards.first.locator(".pipe-film.playing").wait_for(timeout=4000)
        assert page.locator(".pipe-film.playing").count() == 1
        assert cards.last.locator(".pipe-value").evaluate(
            "el => Math.round(parseFloat(getComputedStyle(el).getPropertyValue('--pipe-percent')))") == 22
        dialog = page.locator("#ratingModal")
        for width in (768, 1024, 1280):
            page.set_viewport_size({"width": width, "height": 900})
            if width == 768:
                assert page.locator("#navLinks").is_hidden()
                page.locator("#burgerBtn").click()
                assert page.locator("#navLinks").is_visible()
                page.locator("#burgerBtn").click()
            assert cards.locator(".pipe-more:visible").all_text_contents() == ["Подробнее"] * 3
            assert cards.evaluate_all("""cards => cards.every(card => {
                const rect = selector => card.querySelector(selector).getBoundingClientRect();
                const box = card.getBoundingClientRect();
                const more = rect('.pipe-more');
                const title = rect('.pipe-title');
                return more.top >= box.top && more.top - box.top < 28
                    && box.right - more.right < 24 && more.right <= box.right
                    && (title.right <= more.left || title.top >= more.bottom)
                    && Math.abs(rect('.pipe-film').bottom - box.bottom) < 2;
            })"""), width
        for i in range(3):
            card = cards.nth(i)
            button = card.locator(".pipe-more")
            button.click()
            assert dialog.locator("#ratingModalTitle").text_content() == card.locator(".pipe-title").text_content()
            assert dialog.locator("#ratingModalDesc").is_visible()
            assert dialog.locator("#ratingModalDesc").text_content().strip()
            page.keyboard.press("Escape")
            assert button.evaluate("el => el === document.activeElement")
        cards.first.locator(".pipe-film button").click()
        assert cards.first.locator(".pipe-film.playing").is_visible()
        assert page.locator(".pipe-film.playing").count() == 1
        page.set_viewport_size({"width": 375, "height": 780})
        assert cards.locator(".pipe-film:visible").count() == 0
        for i in range(3):
            cards.nth(i).locator(".pipe-more").click()
            scene = dialog.locator('.pipe-film.playing > svg[role="img"]')
            scene.wait_for()
            assert scene.get_attribute("aria-label") == scenes.nth(i).get_attribute("aria-label")
            assert page.locator(".pipe-film.playing").count() == 1
            assert scene.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
            # The mobile copy must not duplicate SVG gradient IDs from the hidden cards.
            assert page.locator("linearGradient[id]").evaluate_all(
                "els => new Set(els.map(el => el.id)).size === els.length")
            film = dialog.locator(".pipe-film")
            film.evaluate("el => el.getAnimations({subtree:true}).forEach(a => a.finish())")
            page.wait_for_function("""() => document.querySelector('#pipeDialogFilm .pipe-film')
                .getAnimations().some(a => a.animationName === 'pipe-finish'
                    && a.playState === 'running' && a.currentTime < 1000)""", timeout=2000)
            assert dialog.locator("#ratingModalTitle").text_content() == cards.nth(i).locator(".pipe-title").text_content()
            film.locator("button").click()
            assert film.evaluate("""el => el.getAnimations({subtree:true})
                .some(a => a.playState === 'running')""")
            page.keyboard.press("Escape")
            assert dialog.locator(".pipe-film").count() == 0
        cards.first.locator(".pipe-more").click()
        for i in (1, 2, 0):
            dialog.locator("#pipeContinue").click()
            assert (dialog.locator("#ratingModalTitle").text_content()
                    == cards.nth(i).locator(".pipe-title").text_content())
            assert dialog.locator(".pipe-film.playing").count() == 1
        page.keyboard.press("Escape")
        page.emulate_media(reduced_motion="reduce")
        cards.last.locator(".pipe-more").click()
        assert dialog.locator(".pipe-rating").is_visible()
        assert dialog.locator(".pipe-rating button").is_hidden()
        assert dialog.locator(".pipe-rating").evaluate(
            "el => el.getAnimations({subtree:true}).length === 0")
        page.keyboard.press("Escape")
        page.emulate_media(reduced_motion="no-preference")
        page.set_viewport_size({"width": 1280, "height": 900})

        page.goto(base+"/index.html")
        # The favicon is shared by all public pages and rendered at every
        # standard browser / PWA size, including the vector version.
        assert page.locator('link[rel="icon"][type="image/svg+xml"]').get_attribute("href").endswith(
            "favicon.svg?v=focus1")
        svg_icon = (site / "favicon.svg").read_text(encoding="utf-8")
        assert '#13cde0' in svg_icon and '#f7f8fa' in svg_icon and '#000' in svg_icon
        for icon_name, size in (
            ("favicon-16x16.png", 16), ("favicon-32x32.png", 32),
            ("apple-touch-icon.png", 180), ("android-chrome-192x192.png", 192),
            ("android-chrome-512x512.png", 512),
        ):
            data = (site / icon_name).read_bytes()
            assert data[:8] == bytes.fromhex("89504e470d0a1a0a"), icon_name
            assert int.from_bytes(data[16:20], "big") == size, icon_name
            assert int.from_bytes(data[20:24], "big") == size, icon_name
        assert (site / "favicon.ico").read_bytes().startswith(bytes.fromhex("00000100"))
        # The public page background, navigation and footer are unchanged.
        # Only individual content blocks have brighter layered surfaces.
        assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bg-body').trim()") == "#05070b"
        assert page.locator(".current-rating-section").evaluate(
            "el => getComputedStyle(el).backgroundImage") == "none"
        # The rating header is an open editorial layout; cards retain dark surfaces.
        for surface in (".hero-text", ".hero-counter"):
            assert page.locator(surface).first.evaluate(
                "el => getComputedStyle(el).backgroundImage") == "none"
        for surface in (".media-card", ".rating-appeal-strip"):
            assert "gradient" in page.locator(surface).first.evaluate(
                "el => getComputedStyle(el).backgroundImage"), surface
        # The approved editorial card has a logo/title/status heading,
        # a soft accent percentage line and an archive link.
        rating_cards = page.locator("#mediaGrid .media-card")
        rating_cards.first.wait_for(state="visible")
        # The front page displays one row of up to three cards on desktop.
        assert 1 <= rating_cards.count() <= 3
        assert not page.locator("#ratingStatus").inner_text().startswith("Обновлено:")
        assert rating_cards.first.locator(".media-name, .rating-headline, .media-footer .link-button").count() == 3
        assert rating_cards.first.locator(".rating-headline-label").inner_text() in ("спорных сообщений", "нет данных за 24 часа")
        assert rating_cards.first.locator(".media-level-badge, .rating-caption-row").count() == 0
        assert rating_cards.first.locator('.small-graph').count() == 0
        assert rating_cards.first.locator(".media-meta, .media-details, .rating-health, .rating-graph-caption, .rating-caption, .media-footer .badge").count() == 0
        first_card_rect = rating_cards.first.bounding_box()
        first_button_rect = rating_cards.first.locator(".media-footer .link-button").bounding_box()
        assert first_button_rect["width"] >= first_card_rect["width"] - 50
        if page.locator('.media-card[data-publisher="meduza"]').count():
            legal_tags = page.locator('.media-card[data-publisher="meduza"] .media-status-tag').all_inner_texts()
            assert "иноагент" in legal_tags
            assert "нежелательная организация" in legal_tags
        # Desktop defaults to compact interface size without horizontal overflow.
        assert page.evaluate("getComputedStyle(document.body).zoom") == "0.8"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
    finally:
        context.close()

    from browser_about_features_check import features_ui
    features_ui(browser, base)

    from browser_about_section_films_check import section_films_ui
    section_films_ui(browser, base)
