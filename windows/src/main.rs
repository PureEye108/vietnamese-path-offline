//! Vietnamese Path for Windows, Mac and Linux. A window that shows https://vietnamese.pureeye.art, so it always has the newest lessons.
//! The voices of the first level lie inside the program; the page gets them from https://vnpack.localhost/ (Windows)
//! or through window.VNPACK (Mac, Linux: a https page may not load other addresses there). More levels come from GitHub
//! on the page "Learn without internet". After the first start with internet everything that was downloaded works without it.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::{borrow::Cow, net::{TcpStream, ToSocketAddrs}, path::PathBuf, time::Duration};
use tao::{dpi::LogicalSize, event::{Event, WindowEvent}, event_loop::{ControlFlow, EventLoopBuilder}, window::{Icon, WindowBuilder}};
use wry::{http::{Request, Response}, NewWindowResponse, PermissionKind, PermissionResponse, WebContext, WebViewBuilder};

include!(concat!(env!("OUT_DIR"), "/packs.rs"));

const HOST: &str = "vietnamese.pureeye.art";
const HOME: &str = "https://vietnamese.pureeye.art/#/home";
const WAIT: &str = include_str!("wait.html");

fn data_dir() -> PathBuf {
    #[cfg(windows)]
    let base = std::env::var_os("LOCALAPPDATA").map(PathBuf::from);
    #[cfg(target_os = "macos")]
    let base = std::env::var_os("HOME").map(|h| PathBuf::from(h).join("Library/Application Support"));
    #[cfg(not(any(windows, target_os = "macos")))]
    let base = std::env::var_os("XDG_DATA_HOME").map(PathBuf::from).or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".local/share")));
    base.unwrap_or_else(std::env::temp_dir).join("Vietnamese Path")
}

fn online() -> bool {
    (HOST, 443).to_socket_addrs().map(|mut a| a.any(|x| TcpStream::connect_timeout(&x, Duration::from_secs(4)).is_ok())).unwrap_or(false)
}

/// The course itself opens in the window, everything else (YouTube, GitHub, pureeye.art) in the normal browser.
fn ours(url: &str) -> bool {
    let rest = url.strip_prefix("https://").unwrap_or("");
    let host = rest.split(['/', '?', '#']).next().unwrap_or("");
    #[cfg(not(windows))]
    if matches!(host, "www.youtube-nocookie.com" | "www.youtube.com") && (rest.contains("/embed/") || rest.contains("/iframe_api")) { return true; } // here also the frame of a film asks
    host == HOST || url.starts_with("about:") || url.starts_with("data:") || url.starts_with("blob:https://vietnamese.pureeye.art/")
}

fn outside(url: &str) {
    if !(url.starts_with("https://") || url.starts_with("http://")) {
        return;
    }
    #[cfg(windows)]
    unsafe {
        use windows_sys::Win32::UI::{Shell::ShellExecuteW, WindowsAndMessaging::SW_SHOWNORMAL};
        let w = |s: &str| s.encode_utf16().chain([0]).collect::<Vec<u16>>();
        ShellExecuteW(std::ptr::null_mut(), w("open").as_ptr(), w(url).as_ptr(), std::ptr::null(), std::ptr::null(), SW_SHOWNORMAL);
    }
    #[cfg(not(windows))]
    let _ = std::process::Command::new(if cfg!(target_os = "macos") { "open" } else { "xdg-open" }).arg(url).spawn();
}

fn log(text: &str) { // only for the automatic test
    if let Some(p) = std::env::var_os("VNPATH_LOG") {
        use std::io::Write;
        if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(p) { let _ = writeln!(f, "{text}"); }
    }
}

fn message(text: &str) {
    log(text);
    if std::env::var_os("VNPATH_LOG").is_some() { return; }
    #[cfg(windows)]
    unsafe {
        use windows_sys::Win32::UI::WindowsAndMessaging::{MessageBoxW, MB_ICONINFORMATION};
        let w = |s: &str| s.encode_utf16().chain([0]).collect::<Vec<u16>>();
        MessageBoxW(std::ptr::null_mut(), w(text).as_ptr(), w("Vietnamese Path").as_ptr(), MB_ICONINFORMATION);
    }
    #[cfg(not(windows))]
    eprintln!("{text}");
}

fn pack(r: &Request<Vec<u8>>) -> Response<Cow<'static, [u8]>> {
    let name = r.uri().path().trim_start_matches('/');
    let b = Response::builder().header("access-control-allow-origin", "*").header("cache-control", "no-store").header("content-type", "application/octet-stream");
    match PACKS.iter().find(|(n, _)| *n == name) {
        Some((_, d)) => b.status(200).body(Cow::Borrowed(*d)).unwrap(),
        None => b.status(404).body(Cow::Borrowed(&b""[..])).unwrap(),
    }
}

#[cfg(not(windows))]
fn base64(d: &[u8]) -> String {
    const A: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut o = String::with_capacity(d.len() / 3 * 4 + 4);
    for c in d.chunks(3) {
        let n = (c[0] as u32) << 16 | (*c.get(1).unwrap_or(&0) as u32) << 8 | *c.get(2).unwrap_or(&0) as u32;
        for i in 0..4 { o.push(if i <= c.len() { A[(n >> (18 - 6 * i) & 63) as usize] as char } else { '=' }); }
    }
    o
}

/// Copy, paste, close and quit with the keyboard: a Mac program has these keys only when it has a menu.
#[cfg(target_os = "macos")]
fn menu() -> Option<muda::Menu> {
    use muda::{Menu, PredefinedMenuItem as P, Submenu};
    let m = Menu::new();
    let app = Submenu::with_items("Vietnamese Path", true, &[&P::hide(None), &P::hide_others(None), &P::show_all(None), &P::separator(), &P::quit(None)]).ok()?;
    let edit = Submenu::with_items("Edit", true, &[&P::undo(None), &P::redo(None), &P::separator(), &P::cut(None), &P::copy(None), &P::paste(None), &P::select_all(None)]).ok()?;
    let win = Submenu::with_items("Window", true, &[&P::minimize(None), &P::fullscreen(None), &P::close_window(None)]).ok()?;
    m.append_items(&[&app, &edit, &win]).ok()?;
    m.init_for_nsapp();
    Some(m)
}

#[cfg(windows)]
const START: &str = "window.VNPATHAPP = 'windows';";
#[cfg(target_os = "macos")]
const START: &str = concat!("window.VNPATHAPP = 'mac';", include_str!("pack.js"));
#[cfg(not(any(windows, target_os = "macos")))]
const START: &str = concat!("window.VNPATHAPP = 'linux';", include_str!("pack.js"));

#[allow(dead_code)]
enum Again { Try, Seen, Pack(String), Run(String) }

/// Only in test builds (cargo build --features remote): the test program on GitHub puts questions into a folder and gets the answers of the page there.
#[cfg(feature = "remote")]
fn remote(to: tao::event_loop::EventLoopProxy<Again>) {
    let Some(d) = std::env::var_os("VNPATH_REMOTE").map(PathBuf::from) else { return };
    std::thread::spawn(move || loop {
        std::thread::sleep(Duration::from_millis(100));
        if let Ok(t) = std::fs::read_to_string(d.join("in.js")) { let _ = std::fs::remove_file(d.join("in.js")); if to.send_event(Again::Run(t)).is_err() { return; } }
    });
}
#[cfg(feature = "remote")]
fn answer(body: &str) {
    if let (Some(d), Some((id, text))) = (std::env::var_os("VNPATH_REMOTE").map(PathBuf::from), body.strip_prefix("res:").and_then(|x| x.split_once(':'))) {
        let _ = std::fs::write(d.join("part"), text); let _ = std::fs::rename(d.join("part"), d.join(format!("{}.json", id.replace(['/', '\\', '.'], "")))); }
}

fn main() {
    let dir = data_dir();
    let _ = std::fs::create_dir_all(&dir);
    let seen = dir.join("started.txt");
    let events = EventLoopBuilder::<Again>::with_user_event().build();
    let icon = Icon::from_rgba(include_bytes!("../icon.rgba").to_vec(), 64, 64).ok();
    let window = match WindowBuilder::new().with_title("Vietnamese Path · vietnamese.pureeye.art").with_inner_size(LogicalSize::new(1120.0, 800.0)).with_min_inner_size(LogicalSize::new(360.0, 520.0)).with_window_icon(icon).build(&events) {
        Ok(w) => w,
        Err(e) => return message(&format!("The window could not be opened: {e}")),
    };
    log("window");
    #[cfg(target_os = "macos")]
    let _menu = menu();
    #[cfg(feature = "remote")]
    remote(events.create_proxy());
    let mut context = WebContext::new(Some(dir.clone()));
    let first = !seen.exists() && !online(); // the very first start needs internet once
    let (again, loaded) = (events.create_proxy(), events.create_proxy());
    let web = WebViewBuilder::new_with_web_context(&mut context)
        .with_background_color((232, 241, 237, 255))
        .with_initialization_script(START)
        .with_autoplay(true)
        .with_hotkeys_zoom(true)
        .with_custom_protocol("vnpack".into(), |_, r| pack(&r))
        .with_navigation_handler(|u| { let o = ours(&u); if !o { outside(&u); } o })
        .with_new_window_req_handler(|u, _| { outside(&u); NewWindowResponse::Deny })
        .with_permission_handler(|k| if matches!(k, PermissionKind::Microphone) { PermissionResponse::Allow } else { PermissionResponse::Default })
        .with_ipc_handler(move |r| {
            let b = r.body().as_str();
            #[cfg(feature = "remote")]
            answer(b);
            if b == "again" { let _ = again.send_event(Again::Try); } else if let Some(n) = b.strip_prefix("pack:") { let _ = again.send_event(Again::Pack(n.into())); }
        })
        .with_on_page_load_handler(move |e, u| { if matches!(e, wry::PageLoadEvent::Finished) && u.starts_with("https://vietnamese.pureeye.art/") { let _ = loaded.send_event(Again::Seen); } });
    #[cfg(windows)]
    let web = {
        use wry::WebViewBuilderExtWindows;
        let web = web.with_https_scheme(true);
        match std::env::var("VNPATH_TEST_ARGS") { Ok(a) => web.with_additional_browser_args(a), _ => web }
    };
    let web = if first { web.with_html(WAIT) } else { web.with_url(HOME) };
    #[cfg(windows)]
    let web = web.build(&window);
    #[cfg(target_os = "macos")]
    let web = web.build(&window);
    #[cfg(not(any(windows, target_os = "macos")))]
    let web = { use tao::platform::unix::WindowExtUnix; use wry::WebViewBuilderExtUnix; web.build_gtk(window.default_vbox().unwrap()) };
    let web = match web {
        Ok(w) => w,
        #[cfg(not(windows))]
        Err(e) => return message(&format!("Vietnamese Path could not start: {e}")),
        #[cfg(windows)]
        Err(e) => {
            message(&format!("Vietnamese Path needs the free \"WebView2 Runtime\" of Microsoft. Its page opens now. Install it, then start Vietnamese Path again.\n\n({e})"));
            return outside("https://developer.microsoft.com/microsoft-edge/webview2/consumer/");
        }
    };
    log("web view");
    events.run(move |event, _, flow| {
        *flow = ControlFlow::Wait;
        match event {
            Event::UserEvent(Again::Try) => { if online() { let _ = web.load_url(HOME); } else { let _ = web.evaluate_script("document.body.className='no'"); } }
            Event::UserEvent(Again::Seen) => { log("page"); let _ = std::fs::write(&seen, "1"); }
            #[cfg(not(windows))]
            Event::UserEvent(Again::Pack(n)) => {
                let d = PACKS.iter().find(|(k, _)| *k == n).map(|(_, d)| *d).unwrap_or_default();
                let n: String = n.chars().filter(|c| c.is_ascii_alphanumeric() || "-_.".contains(*c)).collect();
                let parts = d.len().div_ceil(300_000); // small pieces: the Mac did not answer to one text of 7 MB
                if parts == 0 { let _ = web.evaluate_script(&format!("window.VNPACKED&&VNPACKED('{n}',0,0,'')")); }
                let mut good = 0;
                for (i, c) in d.chunks(300_000).enumerate() { if web.evaluate_script(&format!("window.VNPACKED&&VNPACKED('{n}',{i},{parts},'{}')", base64(c))).is_ok() { good += 1; } }
                log(&format!("voices {n}: {} bytes, {good} of {parts} parts sent", d.len()));
            }
            #[cfg(feature = "remote")]
            Event::UserEvent(Again::Run(t)) => { let _ = web.evaluate_script(&t); }
            Event::WindowEvent { event: WindowEvent::CloseRequested, .. } => *flow = ControlFlow::Exit,
            _ => {}
        }
        let _ = &window;
    });
}
