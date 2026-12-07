//! Arm R of the maps layout spec (docs/superpowers/specs/2026-12-06-maps-layout.md): one agent's candidates weighed
//! over the layout, called once an agent from Python by ctypes (swarm/maps/native.py), as arm N is called.
//!
//! The layout is the one `swarm.maps.layout.build` makes: agent i's row runs from `ptr[i]` to `ptr[i + 1]` over
//! `code` (its stations' numbers, increasing) and `pos` (their positions, re and im side by side). `slot` is the
//! scratch row, one entry a station, -1 between calls.
//!
//! Python allocates every output (w, b, their count and the hand-back flag); this crate allocates nothing that
//! crosses the boundary and frees nothing it was given (decision 2). Every bound is checked here again with signed
//! lengths before anything is read by it, and a bad call returns a negative code having read and written nothing out
//! of range and left the scratch row as it found it (decision 4). The sums are this crate's own, left to right, with
//! |p|^2 = re^2 + im^2, so w may differ from V's in the last bits; decision 3 is what it must meet.

use std::panic::{catch_unwind, AssertUnwindSafe};
use std::slice;

/// The interface's version; swarm/maps/native.py refuses a library that speaks another.
pub const ABI: i32 = 1;

pub const BAD_LENGTH: i32 = -1; // a negative length, or a missing array with entries
pub const BAD_AGENT: i32 = -2; // the agent isn't one of the layout's
pub const BAD_DRAW: i32 = -3; // a drawn agent isn't one of the layout's
pub const BAD_ROW: i32 = -4; // a row read starts below 0, ends before it starts or ends past the entries
pub const BAD_STATION: i32 = -5; // a station number read is out of the scratch row
pub const UNORDERED: i32 = -6; // a row read doesn't number its stations in increasing order
pub const SHORT_OUTPUT: i32 = -7; // w and b hold fewer entries than the draw
pub const DIRTY_SLOT: i32 = -8; // the scratch row marks a station with anything but a's entry for it
pub const PANICKED: i32 = -9; // a bug here: caught, never unwound into the caller

/// V's band (swarm.maps.partners SPREAD_LOW, SPREAD_HIGH, SPREAD_SHARE): a side's spread must be at least `low`, at
/// most `high` and more than `share` times the side's sum of |p|^2, or the agent is handed back.
#[derive(Clone, Copy)]
pub struct Band {
    pub low: f64,
    pub high: f64,
    pub share: f64,
}

/// A checked view of the layout: `ptr` holds one more entry than the agents, `pos` two numbers an entry of `code`.
pub struct Layout<'a> {
    pub ptr: &'a [i64],
    pub code: &'a [i64],
    pub pos: &'a [f64],
}

/// Agent `agent`'s row as indices into code, checked: within the entries, its stations in the scratch row and
/// increasing. `agent` is in range.
fn row(lay: &Layout, agent: usize, stations: usize) -> Result<(usize, usize), i32> {
    let (lo, hi) = (lay.ptr[agent], lay.ptr[agent + 1]);
    if lo < 0 || lo > hi || hi > lay.code.len() as i64 {
        return Err(BAD_ROW);
    }
    let (lo, hi) = (lo as usize, hi as usize);
    let mut last = -1i64;
    for &c in &lay.code[lo..hi] {
        if c as usize >= stations {
            // a negative number becomes larger than any number of stations here
            return Err(BAD_STATION);
        }
        if c <= last {
            return Err(UNORDERED);
        }
        last = c;
    }
    Ok((lo, hi))
}

/// One side's spread and its sum of |p|^2 over the shared stations, in the row's order: the mean first, then the
/// squared distances from it, as V computes them.
fn spread<I: Iterator<Item = (f64, f64)>>(points: impl Fn() -> I, n: f64) -> (f64, f64) {
    let (mut re, mut im) = (0.0, 0.0);
    for (r, i) in points() {
        re += r;
        im += i;
    }
    let (mr, mi) = (re / n, im / n);
    let (mut s, mut total) = (0.0, 0.0);
    for (r, i) in points() {
        let (dr, di) = (r - mr, i - mi);
        s += dr * dr + di * di;
        total += r * r + i * i;
    }
    (s, total)
}

fn in_band(s: f64, total: f64, band: Band) -> bool {
    s >= band.low && s <= band.high && s > band.share * total // NaN fails every comparison
}

/// Arm R for agent `a` and its draw: Ok(Some(count)) with w[..count] and b[..count] the (w, b) of each drawn agent
/// sharing 2 or more stations with a, in the draw's order; Ok(None) where a side's spread is out of the band, so the
/// agent goes back to A; Err(code) for a bad call, with the scratch row as it was.
pub fn weigh(lay: &Layout, slot: &mut [i64], a: i64, drawn: &[i64], band: Band, w: &mut [f64], b: &mut [i64])
    -> Result<Option<usize>, i32> {
    let agents = lay.ptr.len() as i64 - 1; // an empty ptr gives -1, so no agent is in range
    if lay.pos.len() != 2 * lay.code.len() {
        return Err(BAD_LENGTH);
    }
    if !(0..agents).contains(&a) {
        return Err(BAD_AGENT);
    }
    if w.len() < drawn.len() || b.len() < drawn.len() {
        return Err(SHORT_OUTPUT);
    }
    let stations = slot.len();
    let (mine_lo, mine_hi) = row(lay, a as usize, stations)?;
    for &d in drawn {
        if !(0..agents).contains(&d) {
            return Err(BAD_DRAW);
        }
        row(lay, d as usize, stations)?;
    }
    for j in mine_lo..mine_hi {
        slot[lay.code[j] as usize] = j as i64;
    }
    let answer = weigh_marked(lay, slot, (mine_lo, mine_hi), drawn, band, w, b);
    for j in mine_lo..mine_hi {
        slot[lay.code[j] as usize] = -1;
    }
    answer
}

/// `weigh` with a's stations marked in the scratch row and every row checked.
fn weigh_marked(lay: &Layout, slot: &[i64], mine: (usize, usize), drawn: &[i64], band: Band, w: &mut [f64],
                b: &mut [i64]) -> Result<Option<usize>, i32> {
    let pos = |j: usize| (lay.pos[2 * j], lay.pos[2 * j + 1]);
    let mut count = 0;
    for &d in drawn {
        let (lo, hi) = (lay.ptr[d as usize] as usize, lay.ptr[d as usize + 1] as usize);
        let mut n = 0usize;
        for j in lo..hi {
            let at_a = slot[lay.code[j] as usize];
            if at_a >= 0 {
                // a mark is an entry of a's row holding this very station, or the row isn't as weigh left it
                if at_a < mine.0 as i64 || at_a >= mine.1 as i64 || lay.code[at_a as usize] != lay.code[j] {
                    return Err(DIRTY_SLOT);
                }
                n += 1;
            }
        }
        if n < 2 {
            continue;
        }
        let shared = || (lo..hi).filter_map(|j| {
            let at_a = slot[lay.code[j] as usize];
            (at_a >= 0).then_some((at_a as usize, j))
        });
        let (sa, ta) = spread(|| shared().map(|(i, _)| pos(i)), n as f64);
        let (sd, td) = spread(|| shared().map(|(_, j)| pos(j)), n as f64);
        if !in_band(sa, ta, band) || !in_band(sd, td, band) {
            return Ok(None);
        }
        w[count] = 1.0 / (1.0 / sa + 1.0 / sd);
        b[count] = d;
        count += 1;
    }
    Ok(Some(count))
}

unsafe fn view<'a, T>(p: *const T, n: usize) -> &'a [T] {
    if n == 0 {
        &[]
    } else {
        slice::from_raw_parts(p, n)
    }
}

unsafe fn view_mut<'a, T>(p: *mut T, n: usize) -> &'a mut [T] {
    if n == 0 {
        &mut []
    } else {
        slice::from_raw_parts_mut(p, n)
    }
}

#[no_mangle]
pub extern "C" fn weigh_abi() -> i32 {
    ABI
}

/// The C entry: lengths are signed and checked, every array is the caller's, and the answer goes to w, b, count and
/// handed_back. Returns 0, or a negative code with count and handed_back set to 0.
///
/// # Safety
/// Each pointer, where its length is above 0, must point to that many valid elements (ptr to agents + 1, pos to 2 x
/// entries), and w, b, slot, count and handed_back must not overlap anything else passed.
#[no_mangle]
pub unsafe extern "C" fn weigh_agent(ptr: *const i64, agents: i64, code: *const i64, pos: *const f64, entries: i64,
                                     stations: i64, slot: *mut i64, a: i64, drawn: *const i64, n_drawn: i64,
                                     low: f64, high: f64, share: f64, w: *mut f64, b: *mut i64, out_len: i64,
                                     count: *mut i64, handed_back: *mut i32) -> i32 {
    if count.is_null() || handed_back.is_null() {
        return BAD_LENGTH;
    }
    *count = 0;
    *handed_back = 0;
    let lengths_bad = agents < 0 || agents == i64::MAX || entries < 0 || entries > i64::MAX / 2 || stations < 0
        || n_drawn < 0 || out_len < 0;
    let missing = ptr.is_null() || (entries > 0 && (code.is_null() || pos.is_null()))
        || (stations > 0 && slot.is_null()) || (n_drawn > 0 && drawn.is_null())
        || (out_len > 0 && (w.is_null() || b.is_null()));
    if lengths_bad || missing {
        return BAD_LENGTH;
    }
    let lay = Layout {
        ptr: view(ptr, agents as usize + 1),
        code: view(code, entries as usize),
        pos: view(pos, 2 * entries as usize),
    };
    let slot = view_mut(slot, stations as usize);
    let drawn = view(drawn, n_drawn as usize);
    let (w, b) = (view_mut(w, out_len as usize), view_mut(b, out_len as usize));
    let band = Band { low, high, share };
    match catch_unwind(AssertUnwindSafe(|| weigh(&lay, slot, a, drawn, band, w, b))) {
        Ok(Ok(Some(n))) => {
            *count = n as i64;
            0
        }
        Ok(Ok(None)) => {
            *handed_back = 1;
            0
        }
        Ok(Err(code)) => code,
        Err(_) => PANICKED,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const BAND: Band = Band { low: 1e-300, high: 1e300, share: 1e-24 };

    /// The tests' hand-built layout, as tests/swarm/maps_layout_cases.py's `small` builds it: agent 0 holds stations
    /// 0 to 3; agent 1 shares none of them, 2 shares one, 3 shares two, 4 all four.
    struct Small {
        ptr: Vec<i64>,
        code: Vec<i64>,
        pos: Vec<f64>,
        slot: Vec<i64>,
    }

    fn small(scale: f64) -> Small {
        let rows: [&[i64]; 5] = [&[0, 1, 2, 3], &[4, 5, 6], &[0, 4, 5], &[1, 3, 6], &[0, 1, 2, 3]];
        let (mut ptr, mut code, mut pos) = (vec![0i64], vec![], vec![]);
        for (agent, r) in rows.iter().enumerate() {
            for &s in r.iter() {
                code.push(s);
                pos.push(scale * (s as f64 + 0.25 * agent as f64));
                pos.push(scale * (2.0 * s as f64 - 0.5 * agent as f64 + (s * s) as f64 * 0.125));
            }
            ptr.push(code.len() as i64);
        }
        Small { ptr, code, pos, slot: vec![-1; 7] }
    }

    fn run(s: &mut Small, a: i64, drawn: &[i64]) -> (Result<Option<usize>, i32>, Vec<f64>, Vec<i64>) {
        let (mut w, mut b) = (vec![0.0; drawn.len()], vec![0; drawn.len()]);
        let lay = Layout { ptr: &s.ptr, code: &s.code, pos: &s.pos };
        let answer = weigh(&lay, &mut s.slot, a, drawn, BAND, &mut w, &mut b);
        (answer, w, b)
    }

    #[test]
    fn weighs_the_candidates_sharing_two_or_more_in_the_draw_s_order() {
        let mut s = small(1.0);
        let (answer, w, b) = run(&mut s, 0, &[4, 1, 2, 3]);
        assert_eq!(answer, Ok(Some(2)));
        assert_eq!(&b[..2], &[4, 3]);
        assert!(w[0] > 0.0 && w[1] > 0.0);
        assert!(s.slot.iter().all(|&x| x == -1));
    }

    #[test]
    fn a_pair_s_weight_is_v_s_formula() {
        // agent 0 and 3 share stations 1 and 3: two points a side, each spread half the squared distance between them
        let mut s = small(1.0);
        let (answer, w, _) = run(&mut s, 0, &[3]);
        assert_eq!(answer, Ok(Some(1)));
        let side = |agent: f64| {
            let p = |st: f64| (st + 0.25 * agent, 2.0 * st - 0.5 * agent + st * st * 0.125);
            let ((r1, i1), (r3, i3)) = (p(1.0), p(3.0));
            ((r1 - r3).powi(2) + (i1 - i3).powi(2)) / 2.0
        };
        let expected = 1.0 / (1.0 / side(0.0) + 1.0 / side(3.0));
        assert!((w[0] - expected).abs() <= 1e-15 * expected, "{} {}", w[0], expected);
    }

    #[test]
    fn no_candidates_weigh_nothing() {
        let mut s = small(1.0);
        assert_eq!(run(&mut s, 0, &[]).0, Ok(Some(0)));
        assert_eq!(run(&mut s, 0, &[1, 2]).0, Ok(Some(0)));
    }

    #[test]
    fn spreads_out_of_the_band_hand_the_agent_back() {
        for scale in [0.0, 1e-160, 1e160] {
            let mut s = small(scale);
            assert_eq!(run(&mut s, 0, &[1, 2, 3, 4]).0, Ok(None), "{scale}");
            assert!(s.slot.iter().all(|&x| x == -1));
        }
    }

    #[test]
    fn equal_positions_far_from_the_origin_hand_back() {
        let mut s = small(1.0);
        for j in 0..s.code.len() {
            s.pos[2 * j] = 1e9 + 0.1;
            s.pos[2 * j + 1] = 0.7;
        }
        assert_eq!(run(&mut s, 0, &[4]).0, Ok(None));
    }

    #[test]
    fn bad_agents_draws_and_outputs_are_refused_with_the_row_clean() {
        let mut s = small(1.0);
        assert_eq!(run(&mut s, -1, &[3]).0, Err(BAD_AGENT));
        assert_eq!(run(&mut s, 5, &[3]).0, Err(BAD_AGENT));
        assert_eq!(run(&mut s, 0, &[5]).0, Err(BAD_DRAW));
        assert_eq!(run(&mut s, 0, &[-1]).0, Err(BAD_DRAW));
        let lay = Layout { ptr: &s.ptr, code: &s.code, pos: &s.pos };
        let (mut w, mut b) = (vec![0.0; 1], vec![0; 1]);
        assert_eq!(weigh(&lay, &mut s.slot, 0, &[3, 4], BAND, &mut w, &mut b), Err(SHORT_OUTPUT));
        assert!(s.slot.iter().all(|&x| x == -1));
    }

    #[test]
    fn broken_rows_are_refused_before_anything_is_marked() {
        let base = small(1.0);
        let cases: Vec<(Box<dyn Fn(&mut Small)>, i32)> = vec![
            (Box::new(|s: &mut Small| s.ptr.swap(1, 2)), BAD_ROW),
            (Box::new(|s: &mut Small| *s.ptr.last_mut().unwrap() += 1), BAD_ROW),
            (Box::new(|s: &mut Small| s.ptr[0] = -1), BAD_ROW),
            (Box::new(|s: &mut Small| s.code[16] = 7), BAD_STATION),
            (Box::new(|s: &mut Small| s.code[13] = -1), BAD_STATION),
            (Box::new(|s: &mut Small| s.code.swap(0, 1)), UNORDERED),
            (Box::new(|s: &mut Small| s.code[16] = s.code[15]), UNORDERED),
            (Box::new(|s: &mut Small| s.slot.truncate(6)), BAD_STATION),
            (Box::new(|s: &mut Small| { s.pos.pop(); }), BAD_LENGTH),
        ];
        for (k, (change, expected)) in cases.into_iter().enumerate() {
            let mut s = Small { ptr: base.ptr.clone(), code: base.code.clone(), pos: base.pos.clone(),
                                slot: base.slot.clone() };
            change(&mut s);
            assert_eq!(run(&mut s, 0, &[1, 2, 3, 4]).0, Err(expected), "case {k}");
            assert!(s.slot.iter().all(|&x| x == -1), "case {k}");
        }
    }

    #[test]
    fn w_or_b_shorter_than_the_draw_is_refused() {
        let mut s = small(1.0);
        let lay = Layout { ptr: &s.ptr, code: &s.code, pos: &s.pos };
        for (nw, nb) in [(1, 2), (2, 1)] {
            let (mut w, mut b) = (vec![0.0; nw], vec![0; nb]);
            assert_eq!(weigh(&lay, &mut s.slot, 0, &[3, 4], BAND, &mut w, &mut b), Err(SHORT_OUTPUT), "{nw} {nb}");
        }
    }

    #[test]
    fn marks_pointing_outside_the_agent_s_row_are_refused() {
        // station 0 isn't agent 3's; its mark points below agent 3's row, at agent 0's entry for station 0
        let mut s = small(1.0);
        s.slot[0] = 0;
        assert_eq!(run(&mut s, 3, &[4]).0, Err(DIRTY_SLOT));
        // station 6 isn't agent 0's; its mark points past agent 0's row, at agent 3's entry for station 6
        let mut s = small(1.0);
        s.slot[6] = 12;
        assert_eq!(run(&mut s, 0, &[3]).0, Err(DIRTY_SLOT));
    }

    #[test]
    fn a_candidate_s_side_out_of_the_band_alone_hands_the_agent_back() {
        let mut s = small(1.0);
        for j in s.ptr[4] as usize..s.ptr[5] as usize {
            s.pos[2 * j] = 3.0;
            s.pos[2 * j + 1] = -1.0;
        }
        assert_eq!(run(&mut s, 0, &[4]).0, Ok(None));
        assert_eq!(run(&mut s, 4, &[0]).0, Ok(None)); // and as the agent's own side
    }

    #[test]
    fn a_missing_array_with_entries_is_refused() {
        let mut s = small(1.0);
        let drawn = [1i64, 2, 3, 4];
        let (mut w, mut b, mut count, mut back) = ([0.0; 4], [0i64; 4], -7i64, -7i32);
        let (e, st) = (s.code.len() as i64, s.slot.len() as i64);
        let (ptr, code, pos, slot) = (s.ptr.as_ptr(), s.code.as_ptr(), s.pos.as_ptr(), s.slot.as_mut_ptr());
        let (dp, wp, bp) = (drawn.as_ptr(), w.as_mut_ptr(), b.as_mut_ptr());
        let null_i = std::ptr::null::<i64>();
        let cases: [(*const i64, *const i64, *const f64, *mut i64, *const i64, *mut f64, *mut i64); 7] = [
            (null_i, code, pos, slot, dp, wp, bp),
            (ptr, null_i, pos, slot, dp, wp, bp),
            (ptr, code, std::ptr::null(), slot, dp, wp, bp),
            (ptr, code, pos, std::ptr::null_mut(), dp, wp, bp),
            (ptr, code, pos, slot, null_i, wp, bp),
            (ptr, code, pos, slot, dp, std::ptr::null_mut(), bp),
            (ptr, code, pos, slot, dp, wp, std::ptr::null_mut()),
        ];
        for (k, (p, c, q, sl, d, wv, bv)) in cases.into_iter().enumerate() {
            let code = unsafe {
                weigh_agent(p, 5, c, q, e, st, sl, 0, d, 4, BAND.low, BAND.high, BAND.share, wv, bv, 4, &mut count,
                            &mut back)
            };
            assert_eq!((code, count, back), (BAD_LENGTH, 0, 0), "case {k}");
        }
        assert!(s.slot.iter().all(|&x| x == -1));
    }

    #[test]
    fn a_dirty_scratch_row_is_refused_and_left_as_found() {
        let mut s = small(1.0);
        s.slot[6] = 0; // station 6 marked, though agent 0 doesn't hold it: agent 3's row reads it
        assert_eq!(run(&mut s, 0, &[3]).0, Err(DIRTY_SLOT));
        assert_eq!(s.slot, vec![-1, -1, -1, -1, -1, -1, 0]);
    }

    #[test]
    fn the_c_entry_checks_lengths_and_sets_its_outputs() {
        let mut s = small(1.0);
        let drawn = [1i64, 2, 3, 4];
        let (mut w, mut b, mut count, mut back) = ([0.0; 4], [0i64; 4], -7i64, -7i32);
        let call = |s: &mut Small, agents: i64, entries: i64, stations: i64, n: i64, out: i64, w: &mut [f64],
                    b: &mut [i64], count: &mut i64, back: &mut i32| unsafe {
            weigh_agent(s.ptr.as_ptr(), agents, s.code.as_ptr(), s.pos.as_ptr(), entries, stations,
                        s.slot.as_mut_ptr(), 0, drawn.as_ptr(), n, BAND.low, BAND.high, BAND.share, w.as_mut_ptr(),
                        b.as_mut_ptr(), out, count, back)
        };
        let (e, st) = (s.code.len() as i64, s.slot.len() as i64);
        assert_eq!(call(&mut s, 5, e, st, 4, 4, &mut w, &mut b, &mut count, &mut back), 0);
        assert_eq!((count, back, b[0], b[1]), (2, 0, 3, 4));
        for (agents, entries, stations, n, out) in [(-1, e, st, 4, 4), (5, -1, st, 4, 4), (5, e, -1, 4, 4),
                                                   (5, e, st, -1, 4), (5, e, st, 4, -1), (i64::MAX, e, st, 4, 4),
                                                   (5, i64::MAX, st, 4, 4)] {
            let code = call(&mut s, agents, entries, stations, n, out, &mut w, &mut b, &mut count, &mut back);
            assert_eq!((code, count, back), (BAD_LENGTH, 0, 0));
        }
        assert!(s.slot.iter().all(|&x| x == -1));
        assert_eq!(unsafe {
            weigh_agent(s.ptr.as_ptr(), 5, s.code.as_ptr(), s.pos.as_ptr(), e, st, s.slot.as_mut_ptr(), 0,
                        drawn.as_ptr(), 4, BAND.low, BAND.high, BAND.share, w.as_mut_ptr(), b.as_mut_ptr(), 4,
                        std::ptr::null_mut(), &mut back)
        }, BAD_LENGTH);
        assert_eq!(weigh_abi(), ABI);
    }
}
