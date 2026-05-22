from shiny import App, render, ui
import shinyswatch 
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import matplotlib as mpl
import matplotlib.font_manager
import numpy as np
from pathlib import Path

'''
    STYLE
'''
plt.style.use("ggplot")

tierlist_colors     = {
    "Tier 0": "#EE8782",
    "Tier 1": "#F5C188",
    "Tier 2": "#A0FC8D",
    "Tier 3": "#7F7FF7",
    "Tier 4": "#EE86F7"
}

APP_DIR     = Path(__file__).parent
'''
    DATAFRAME
'''
'''=============================================================================================='''
# MASTER DUEL
db_md_topdecks  = pd.read_parquet(APP_DIR / "data/md_topdecks.parquet")
db_md_topdecks["date"]  = pd.to_datetime(db_md_topdecks["date"], format = "%Y-%m-%dT%H:%M:%S.%fZ")

ranks           = db_md_topdecks["rank"].unique()
md_last_date    = db_md_topdecks["date"].max()
'''=============================================================================================='''
# TCG
db_tcg_topdecks = pd.read_parquet(APP_DIR / "data/tcg_topdecks.parquet")
db_tcg_topdecks["date"] = pd.to_datetime(db_tcg_topdecks["date"], format = "%Y-%m-%dT%H:%M:%S.%fZ")

tcg_last_date   = db_tcg_topdecks["date"].max()
'''=============================================================================================='''
# CARD DATABASE
db_cards        = pd.read_csv(APP_DIR / "data/ygopro_cardinfo.csv")
dict_cards      = {card: card for card in db_cards["name"].to_list()}
'''
    PLOT
'''
def plot_card(format_: str, cards: list, dates: list, ranks: list = []):
    '''
    Function to plot cards usage
    '''
    # get the data for the format
    if (format_ == "MD"):
        df      = db_md_topdecks
        df      = df[df["rank"].isin(ranks)]
    elif (format_ == "TCG"):
        df      = db_tcg_topdecks
    else:
        return
    df          = df[(df["date"].dt.date >= dates[0]) &
                     (df["date"].dt.date <= dates[1])]
    # group by months
    df_year     = df.groupby([df.date.dt.year, df.date.dt.month])["id"].count()
    # plot for each card
    fig, ax         = plt.subplots()
    for card in cards:
        if (format_ == "MD"):
            df_card     = df[((df["main"].str.contains(card, na = False)) | 
                              (df["extra"].str.contains(card, na = False)))]
        else:
            df_card     = df[((df["main"].str.contains(card, na = False)) | 
                              (df["extra"].str.contains(card, na = False)) |
                              (df["side"].str.contains(card, na = False)))]
        df_card_year    = df_card.groupby([df_card.date.dt.year, df_card.date.dt.month])["id"].count()
        df_card_year    = df_card_year.reindex(df_year.index, fill_value = 0)
        # get the value in percents
        percents    = []
        dates       = []
        for (year, month), count in df_card_year.items():
            date        = f"{month:02d}-{year}"
            percent     = count / df_year.loc[(year, month)]
            dates.append(date)
            percents.append(percent)
        
        ax.plot(dates, percents)
    # stylize the graph
    ax.legend(cards)
    ax.tick_params(axis = 'x', labelrotation = 45)
    ax.yaxis.set_major_formatter(ticker.PercentFormatter(xmax = 1))
    ax.xaxis.set_major_locator(ticker.MaxNLocator(nbins = 10))
    # return
    return ax

def plot_deck(format_: str, dates: list, ranks: list = []):
    '''
    Function to plot cards usage
    '''
    # get the data for the format
    if (format_ == "MD"):
        df      = db_md_topdecks
        df      = df[df["rank"].isin(ranks)]
    elif (format_ == "TCG"):
        df      = db_tcg_topdecks
    else:
        return
    df          = df[(df["date"].dt.date >= dates[0]) &
                     (df["date"].dt.date <= dates[1])]
    # group by decks
    df_deck     = df.groupby("deck")["id"].count().sort_values(ascending = False)
    # plot each deck
    counts      = []
    decks       = []
    count_max   = 0
    for deck, count in df_deck.items():
        count_max   = max(count, count_max)
        if (count >= count_max * 0.25):
            decks.append(deck)
            counts.append(count)
        else:
            if (not "Others" in decks):
                decks.append("Others")
                counts.append(count)
            else:
                counts[-1] += count

    fig, ax         = plt.subplots()
    wedges, *_      = ax.pie(counts, autopct = '%1.1f%%', startangle = 90, counterclock = False,)
    # annotate each slice
    for i, (wedge, label) in enumerate(zip(wedges, decks)):
        # midpoint of the slice
        angle   = (wedge.theta1 + wedge.theta2) / 2
        # slightly inner the pie
        x       = wedge.r * 0.95 * plt.np.cos(plt.np.radians(angle))
        y       = wedge.r * 0.95 * plt.np.sin(plt.np.radians(angle))
        # set the end point
        x_out   = 1.1 * np.sign(x)
        y_out   = 1.1 * y
        # set if it's to right or left
        ha      = "left" if x > 0 else "right"
        # annotation setting
        ax.annotate(
            f"{label}",
            xy          = (x, y),
            xytext      = (x_out, y_out),
            fontsize    = 8,
            ha          = ha,
            va          = "center",
            arrowprops  = dict(
                arrowstyle      = "-", 
                color           = wedge.get_facecolor(), 
                lw              = 1.,
                connectionstyle = "angle,angleA=0,angleB=90"),
        )
    # return
    return ax

def table_deck(format_: str, dates: list, ranks: list = []):
    '''
    Function to tabulize the decks
    '''
    # get the data for the format
    if (format_ == "MD"):
        df      = db_md_topdecks
        df      = df[df["rank"].isin(ranks)]
    elif (format_ == "TCG"):
        df      = db_tcg_topdecks
    else:
        return
    # filter by date
    df          = df[(df["date"].dt.date >= dates[0]) &
                     (df["date"].dt.date <= dates[1])]
    df_deck     = df.groupby("deck")["id"].count().sort_values(ascending = False)
    df_sum      = len(df)
    # count the appearances for each deck
    dicts       = []
    app_max     = 0.
    for deck, count in df_deck.items():
        appearance  = count / df_sum
        app_max     = max(app_max, appearance)
        # categorize each deck
        if (appearance >= 0.4):
            tier        = "Tier 0"
        elif (appearance >= app_max * 0.75):
            tier        = "Tier 1"
        elif (appearance >= app_max * 0.5):
            tier        = "Tier 2"
        elif (appearance >= app_max * 0.25):
            tier        = "Tier 3"
        else:
            tier        = "Tier 4"

        dicts.append({
            "Tier"      : tier,
            "Deck"      : deck,
            "Appearance": f"{appearance:0.2%}"
        })
    df_tier     = pd.DataFrame(dicts)
    # return
    return df_tier.style.map(lambda x: f"background-color: {tierlist_colors.get(x, "")}", subset = "Tier")
'''
    UI
'''
app_ui = ui.page_fluid(
    ui.panel_title("Rotary", window_title = "Rotary"),
    ui.tags.style(".selectize-input {max-height: 100px; overflow-y: auto;}"),
    ui.navset_bar(
    ui.nav_panel("Master Duel", 
        ui.markdown(f"Data obtained from [Master Duel Meta](masterduelmeta.com). Last updated on {md_last_date}."),
        ui.layout_columns(
            ui.card(
                ui.card_header("Setting"),
                ui.input_selectize("card_name_md", "Card: ", 
                                   dict_cards,
                                   multiple = True,
                                   selected = ["Mulcharmy Fuwalos"]),
                ui.input_date_range("dates_md", "Date Range",
                                    start = "2026-01-01"),
                ui.input_selectize("ranks_md", "Ranks: ", 
                                {rank: rank for rank in ranks}, 
                                multiple = True,
                                selected = ["Platinum I", "Diamond V", "Diamond I", "Master V", "Master I"])
            ),
            ui.navset_card_underline(
                ui.nav_spacer(),
                ui.nav_panel(
                    "Cards Usage",
                    ui.output_plot("plot_card_md")
                ),
                ui.nav_panel(
                    "Decks Play Rate",
                    ui.output_plot("plot_deck_md"),
                    ui.div(
                        ui.output_table("table_deck_md"),
                        style = "height: 200px; overflow-y: auto;"
                    ),
                ),
                
            ),
            col_widths = (4, 8)
        ),
    ),
    ui.nav_panel("TCG", 
        ui.markdown(f"Data obtained from [YGOPRODeck](https://ygoprodeck.com/) and [Yu-Gi-Oh! Top Decks](https://www.yugiohtopdecks.org/). Last updated on {tcg_last_date}."),
        ui.layout_columns(
            ui.card(
                ui.card_header("Setting"),
                ui.input_selectize("card_name_tcg", "Card: ", 
                                   dict_cards,
                                   multiple = True,
                                   selected = ["Mulcharmy Fuwalos"]),
                ui.input_date_range("dates_tcg", "Date Range",
                                    start = "2026-01-01"),
            ),
            ui.navset_card_underline(
                ui.nav_spacer(),
                ui.nav_panel(
                    "Cards Usage",
                    ui.output_plot("plot_card_tcg")
                ),
                ui.nav_panel(
                    "Decks Play Rate",
                    ui.output_plot("plot_deck_tcg"),
                    ui.div(
                        ui.output_table("table_deck_tcg"),
                        style = "height: 200px; overflow-y: auto;"
                    ),
                ),
                
            ),
            col_widths = (4, 8)
        ),
    ),
    title = "Rotary",
    ),
    theme = shinyswatch.theme.flatly,
)

def server(input, output, session):
    @render.plot
    def plot_card_md():
        return plot_card("MD", input.card_name_md(), input.dates_md(), input.ranks_md())

    @render.plot
    def plot_deck_md():
        return plot_deck("MD", input.dates_md(), input.ranks_md())

    @render.table
    def table_deck_md():
        return table_deck("MD", input.dates_md(), input.ranks_md())
    
    @render.plot
    def plot_card_tcg():
        return plot_card("TCG", input.card_name_tcg(), input.dates_tcg())

    @render.plot
    def plot_deck_tcg():
        return plot_deck("TCG", input.dates_tcg())

    @render.table
    def table_deck_tcg():
        return table_deck("TCG", input.dates_tcg())

app = App(app_ui, server)
