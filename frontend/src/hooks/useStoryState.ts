import { useCallback, useEffect, useRef, useState } from "react";
import { fetchStory, type StoryStateResponse } from "../api";

const POLL_INTERVAL_MS = 2000;

interface UseStoryStateOptions {
	onStoryStateChange?: () => void;
}

export interface StoryStateHook {
	storyState: StoryStateResponse | null;
	pendingCount: number;
	buttonsDisabled: boolean;
	isGenerating: boolean;
	runStoryMutation: (request: () => Promise<StoryStateResponse>) => Promise<void>;
}

export function useStoryState({
	onStoryStateChange,
}: UseStoryStateOptions = {}): StoryStateHook {
	const [storyState, setStoryState] = useState<StoryStateResponse | null>(null);
	const [pendingCount, setPendingCount] = useState(0);
	const storySequenceRef = useRef(0);

	const applyStoryState = useCallback(
		(data: StoryStateResponse) => {
			onStoryStateChange?.();
			setStoryState(data);
		},
		[onStoryStateChange],
	);

	const isGenerating = storyState?.state === "generating";
	const buttonsDisabled = pendingCount > 0 || isGenerating;

	useEffect(() => {
		let cancelled = false;
		storySequenceRef.current += 1;
		const sequence = storySequenceRef.current;
		fetchStory()
			.then((data) => {
				if (!cancelled && sequence === storySequenceRef.current) {
					applyStoryState(data);
				}
			})
			.catch(() => {
				if (!cancelled && sequence === storySequenceRef.current) {
					setStoryState(null);
				}
			});
		return () => {
			cancelled = true;
		};
	}, [applyStoryState]);

	useEffect(() => {
		if (!isGenerating) {
			return;
		}
		let cancelled = false;
		const intervalId = setInterval(() => {
			storySequenceRef.current += 1;
			const sequence = storySequenceRef.current;
			fetchStory()
				.then((data) => {
					if (!cancelled && sequence === storySequenceRef.current) {
						applyStoryState(data);
					}
				})
				.catch(() => {
					if (cancelled || sequence !== storySequenceRef.current) {
						return;
					}
					// Keep polling; the next tick retries the fetch.
				});
		}, POLL_INTERVAL_MS);
		return () => {
			cancelled = true;
			clearInterval(intervalId);
			storySequenceRef.current += 1;
		};
	}, [isGenerating, applyStoryState]);

	const runStoryMutation = useCallback(
		async (request: () => Promise<StoryStateResponse>) => {
			storySequenceRef.current += 1;
			const sequence = storySequenceRef.current;
			setPendingCount((count) => count + 1);
			try {
				const data = await request();
				if (sequence === storySequenceRef.current) {
					applyStoryState(data);
				}
			} catch {
				// Keep the current state so the action can be tried again.
			} finally {
				setPendingCount((count) => count - 1);
			}
		},
		[applyStoryState],
	);

	return { storyState, pendingCount, buttonsDisabled, isGenerating, runStoryMutation };
}
