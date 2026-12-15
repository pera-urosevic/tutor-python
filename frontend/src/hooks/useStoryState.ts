import { useCallback, useEffect, useState } from "react";
import { fetchStory, regenerateStory, type StoryStateResponse } from "../api";
import { useSequenceGuard } from "./useSequenceGuard";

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
	const { next: nextSequence, isStale } = useSequenceGuard();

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
		const sequence = nextSequence();
		const apply = (data: StoryStateResponse) => {
			if (!cancelled && !isStale(sequence)) {
				applyStoryState(data);
			}
		};
		fetchStory()
			.then(async (data) => {
				if (data.state === "idle" && data.story === null) {
					// Nothing is running and no story is stored: start one through the
					// explicit POST path. A 409 means another client already did.
					try {
						apply(await regenerateStory());
						return;
					} catch {
						data = await fetchStory();
					}
				}
				apply(data);
			})
			.catch(() => {
				if (!cancelled && !isStale(sequence)) {
					setStoryState(null);
				}
			});
		return () => {
			cancelled = true;
		};
	}, [applyStoryState, isStale, nextSequence]);

	useEffect(() => {
		if (!isGenerating) {
			return;
		}
		let cancelled = false;
		const intervalId = setInterval(() => {
			const sequence = nextSequence();
			fetchStory()
				.then((data) => {
					if (!cancelled && !isStale(sequence)) {
						applyStoryState(data);
					}
				})
				.catch(() => {
					// Keep polling; the next tick retries the fetch.
				});
		}, POLL_INTERVAL_MS);
		return () => {
			cancelled = true;
			clearInterval(intervalId);
			nextSequence();
		};
	}, [isGenerating, applyStoryState, isStale, nextSequence]);

	const runStoryMutation = useCallback(
		async (request: () => Promise<StoryStateResponse>) => {
			const sequence = nextSequence();
			setPendingCount((count) => count + 1);
			try {
				const data = await request();
				if (!isStale(sequence)) {
					applyStoryState(data);
				}
			} catch {
				// Keep the current state so the action can be tried again.
			} finally {
				setPendingCount((count) => count - 1);
			}
		},
		[applyStoryState, isStale, nextSequence],
	);

	return { storyState, pendingCount, buttonsDisabled, isGenerating, runStoryMutation };
}
