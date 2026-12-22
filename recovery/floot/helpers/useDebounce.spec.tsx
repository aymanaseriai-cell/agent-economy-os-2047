import { act, renderHook, cleanup } from "@testing-library/react";
import { useDebounce } from "./useDebounce";

describe("useDebounce", () => {
  beforeEach(() => jasmine.clock().install());
  afterEach(() => { cleanup(); jasmine.clock().uninstall(); });

  it("returns the initial value immediately", () => {
    const { result } = renderHook(() => useDebounce("initial", 100));
    expect(result.current).toBe("initial");
  });

  it("delays a changed value until the full interval", () => {
    const { result, rerender } = renderHook(({ value }) => useDebounce(value, 100), { initialProps: { value: "a" } });
    rerender({ value: "b" });
    act(() => jasmine.clock().tick(99));
    expect(result.current).toBe("a");
    act(() => jasmine.clock().tick(1));
    expect(result.current).toBe("b");
  });

  it("cancels the previous value after rapid changes", () => {
    const { result, rerender } = renderHook(({ value }) => useDebounce(value, 100), { initialProps: { value: "a" } });
    rerender({ value: "b" });
    act(() => jasmine.clock().tick(60));
    rerender({ value: "c" });
    act(() => jasmine.clock().tick(40));
    expect(result.current).toBe("a");
    act(() => jasmine.clock().tick(60));
    expect(result.current).toBe("c");
  });

  it("restarts the timer when the delay changes", () => {
    const { result, rerender } = renderHook(({ value, delay }) => useDebounce(value, delay), { initialProps: { value: "a", delay: 100 } });
    rerender({ value: "b", delay: 100 });
    act(() => jasmine.clock().tick(50));
    rerender({ value: "b", delay: 200 });
    act(() => jasmine.clock().tick(199));
    expect(result.current).toBe("a");
    act(() => jasmine.clock().tick(1));
    expect(result.current).toBe("b");
  });
});
