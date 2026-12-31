//! Vietnamese Path for Windows. A window that shows https://vietnamese.pureeye.art, so it always has the newest lessons.
//! The voices of the first level lie inside the program; the page gets them from https://vnpack.localhost/. More levels come from GitHub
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
    let base = std::env::var_os("LOCALAPPDATA").or_else(|| std::env::var_os("HOME")).map(PathBuf::from).unwrap_or_else(std::env::temp_dir);
    base.join("Vietnamese Path")
}

fn online() -> bool {
    (HOST, 443).to_socket_addrs().map(|mut a| a.any(|x| TcpStream::connect_timeout(&x, Duration::from_secs(4)).is_ok())).unwrap_or(false)
}

/// The course itself opens in the window, everything else (YouTube, GitHub, pureeye.art) in the normal browser.
fn ours(url: &str) -> bool {
    let rest = url.strip_prefix("https://").unwrap_or("");
    let host = rest.split(['/', '?', '#']).next().unwrap_or("");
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
    let _ = std::process::Command::new("xdg-open").arg(url).spawn();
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

enum Again { Try, Seen }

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
    let mut context = WebContext::new(Some(dir.clone()));
    let first = !seen.exists() && !online(); // the very first start needs internet once
    let (again, loaded) = (events.create_proxy(), events.create_proxy());
    let web = WebViewBuilder::new_with_web_context(&mut context)
        .with_background_color((232, 241, 237, 255))
        .with_initialization_script("window.VNPATHAPP = 'windows';")
        .with_autoplay(true)
        .with_hotkeys_zoom(true)
        .with_custom_protocol("vnpack".into(), |_, r| pack(&r))
        .with_navigation_handler(|u| { let o = ours(&u); if !o { outside(&u); } o })
        .with_new_window_req_handler(|u, _| { outside(&u); NewWindowResponse::Deny })
        .with_permission_handler(|k| if matches!(k, PermissionKind::Microphone) { PermissionResponse::Allow } else { PermissionResponse::Default })
        .with_ipc_handler(move |r| { if r.body() == "again" { let _ = again.send_event(Again::Try); } })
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
    #[cfg(not(windows))]
    let web = { use tao::platform::unix::WindowExtUnix; use wry::WebViewBuilderExtUnix; web.build_gtk(window.default_vbox().unwrap()) };
    let web = match web {
        Ok(w) => w,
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
            Event::WindowEvent { event: WindowEvent::CloseRequested, .. } => *flow = ControlFlow::Exit,
            _ => {}
        }
        let _ = &window;
    });
}
