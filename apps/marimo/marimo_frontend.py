import marimo

__generated_with = "0.18.4"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    mo.md("""
    This dashboard is a placeholder. Use the comparison dashboard instead.
    """)
    return


if __name__ == "__main__":
    app.run()
