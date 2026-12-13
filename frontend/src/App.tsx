import { useEffect, useState } from "react";
import { fetchStory, type StoryStateResponse } from "./api";

export default function App() {
	const [storyState, setStoryState] = useState<StoryStateResponse | null>(null);

	useEffect(() => {
		let cancelled = false;
		fetchStory()
			.then((data) => {
				if (!cancelled) {
					setStoryState(data);
				}
			})
			.catch(() => {
				if (!cancelled) {
					setStoryState(null);
				}
			});
		return () => {
			cancelled = true;
		};
	}, []);

	return (
		<main className="page">
			<h1>Tutor</h1>
			{storyState === null ? <p>Loading...</p> : <p>{storyState.state}</p>}
		</main>
	);
}
