import styles from "./LandingPage.module.css";

interface LandingPageProps {
	onOpenStories: () => void;
	onOpenWords: () => void;
}

export default function LandingPage({ onOpenStories, onOpenWords }: LandingPageProps) {
	return (
		<main className={`page ${styles["landing-page"]}`}>
			<p className={styles["tagline"]}>Learn a language, one word at a time.</p>
			<nav className={styles["landing-menu"]} aria-label="Main">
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
