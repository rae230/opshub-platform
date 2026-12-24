export default {
	webServer: process.env.STACK_URL
		? undefined
		: {
				command: "npm run dev -- --strictPort --port 15173",
				url: "http://localhost:15173",
			},
	use: { baseURL: process.env.STACK_URL || "http://localhost:15173" },
	timeout: 15000,
};
