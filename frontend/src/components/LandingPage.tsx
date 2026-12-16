interface LandingPageProps {
	onOpenStories: () => void;
	onOpenWords: () => void;
}

export default function LandingPage({ onOpenStories, onOpenWords }: LandingPageProps) {
	return (
		<main className="page landing-page">
			<h1>Tutor</h1>
			<nav className="landing-menu" aria-label="Main">
				<a
					href="#stories"
					onClick={(event) => {
						event.preventDefault();
						onOpenStories();
					}}
				>
					Stories
				</a>
				<a
					href="#words"
					onClick={(event) => {
						event.preventDefault();
						onOpenWords();
					}}
				>
					Words
				</a>
			</nav>
		</main>
	);
}
